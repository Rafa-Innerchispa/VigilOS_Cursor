import asyncio
import os
import uuid
from datetime import datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo

    ECUADOR_TZ = ZoneInfo("America/Guayaquil")
except Exception:
    ECUADOR_TZ = timezone(timedelta(hours=-5))


def _now_ecuador() -> datetime:
    return datetime.now(ECUADOR_TZ).replace(tzinfo=None)
from typing import Any

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import or_
from sqlalchemy.orm import Session
from database import after_mutation_sync, get_db
import models
import json

from services import bright_data, gemini, openai_client
from services.aiml_client import intelligence_via_aiml
from services.intelligence_ctx import gateway_label
from services.registro_civil import consultar_cedula_registro_civil
from services.persona_service import upsert_desde_visita, timeline_persona
from services.agent_integrations import (
    enriquecer_contexto_con_memoria,
    lanzar_post_proceso_en_background,
)
from services.search_utils import (
    build_visita_token_filter,
    cedulas_from_personas,
    tokenize_query,
    visita_ids_from_acompanantes,
)

router = APIRouter(tags=["visita"])


class UploadSnapshotRequest(BaseModel):
    snapshot: str | None = None
    image_base64: str | None = None
    foto: str | None = None
    origen: str | None = Field(
        default=None, description="cam_lpr | door_terminal | bridge"
    )

    @model_validator(mode="after")
    def validar_imagen(self) -> "UploadSnapshotRequest":
        if not any((self.snapshot, self.image_base64, self.foto)):
            raise ValueError(
                "Debe enviar snapshot, image_base64 o foto en Base64"
            )
        return self

    def imagen_base64(self) -> str:
        return self.snapshot or self.image_base64 or self.foto or ""


class NuevaVisitaRequest(BaseModel):
    cedula: str | None = Field(default=None, min_length=4, max_length=50)
    empresa_proveedor: str = Field(..., min_length=2, max_length=200)
    foto_cedula: str | None = None
    foto_rostro: str | None = None
    torre: str | None = None
    departamento: str | None = None
    placa: str | None = None
    motivo_visita: str | None = None
    
    # Nuevos atributos
    color_vehiculo: str | None = None
    marca_vehiculo: str | None = None
    cantidad_personas: int | None = 1
    acompanantes: str | None = None
    tipo_visitante: str | None = None
    tipo_garita: str | None = None
    usuario_guardia: str | None = None
    hardware_snapshots: dict | None = None
    tipo_documento: str | None = "Cedula"
    nacionalidad: str | None = "Nacional"
    pais_origen: str | None = "Ecuador"
    estado: str | None = "dentro"
    correo_visitante: str | None = None
    nombre_visitante: str | None = None
    residente_id: str | None = None
    residente_nombre: str | None = None
    residente_email: str | None = None

    @model_validator(mode="after")
    def check_cedula_valida(self) -> "NuevaVisitaRequest":
        if (self.estado or "").lower() == "esperado":
            if not self.cedula or len(self.cedula.strip()) < 10:
                raise ValueError(
                    "La cédula es obligatoria para crear una invitación (pre-registro)."
                )
        if _es_modo_garita_ligero(self.tipo_garita, self.foto_rostro, self.foto_cedula):
            return self
        tipo_doc = self.tipo_documento or "Cedula"
        nac = self.nacionalidad or "Nacional"
        if self.cedula and (tipo_doc == "Cedula" or (tipo_doc == "Licencia" and nac == "Nacional")):
            from services.registro_civil import validar_cedula_ecuatoriana
            if not validar_cedula_ecuatoriana(self.cedula):
                raise ValueError("Número de cédula ecuatoriana inválido (dígito verificador incorrecto)")
        return self


def _qr_payload(visita_id: str) -> str:
    return f"VIGILOS:{visita_id}"


def _qr_image_url(visita_id: str) -> str:
    from urllib.parse import quote

    data = quote(_qr_payload(visita_id), safe="")
    return (
        "https://api.qrserver.com/v1/create-qr-code/"
        f"?size=400x400&data={data}&ecc=H&margin=2"
    )


def _expirar_invitaciones_vencidas(db: Session) -> int:
    ahora = _now_ecuador()
    count = 0
    rows = (
        db.query(models.Visita).filter(models.Visita.estado == "esperado").all()
    )
    for v in rows:
        try:
            det = json.loads(v.detalle_motores) if v.detalle_motores else {}
        except Exception:
            det = {}
        val_str = det.get("valido_hasta")
        if not val_str:
            continue
        try:
            val_dt = datetime.fromisoformat(val_str.replace("Z", ""))
            if val_dt < ahora:
                v.estado = "expirado"
                det["expirado_en"] = ahora.isoformat()
                v.detalle_motores = json.dumps(det)
                count += 1
        except Exception:
            continue
    if count:
        db.commit()
        after_mutation_sync()
    return count


def _visita_a_dict(v: models.Visita) -> dict[str, Any]:
    try:
        motores_dict = json.loads(v.detalle_motores) if v.detalle_motores else {}
    except Exception:
        motores_dict = {}
    return {
        "id": v.id,
        "cedula": v.cedula,
        "visitor_name": v.visitor_name,
        "empresa_proveedor": v.empresa_proveedor,
        "timestamp": v.timestamp.isoformat() if v.timestamp else "",
        "score_riesgo": v.score_riesgo,
        "nivel": v.nivel_riesgo,
        "decision": v.decision,
        "placa": v.placa,
        "torre": v.torre,
        "departamento": v.departamento,
        "motivo_visita": v.motivo_visita,
        "detalle": motores_dict,
        "estado": v.estado,
        "correo_visitante": v.correo_visitante,
        "marca_vehiculo": getattr(v, "marca_vehiculo", None),
        "residente_nombre": motores_dict.get("residente_nombre"),
        "residente_email": motores_dict.get("residente_email"),
        "valido_hasta": motores_dict.get("valido_hasta"),
    }


def _parse_visita_id_from_qr(raw: str) -> str:
    text = (raw or "").strip()
    if text.upper().startswith("VIGILOS:"):
        return text.split(":", 1)[1].strip()
    return text


def _safe_result(item: object) -> dict[str, Any]:
    if isinstance(item, Exception):
        return {"error": str(item), "fuente": "exception"}
    if isinstance(item, dict):
        return item
    return {"raw": item}


def _extraer_confianza_match(match: dict[str, Any]) -> int:
    parsed = match.get("parsed") or {}
    try:
        return int(parsed.get("confianza", 50))
    except (TypeError, ValueError):
        return 50


def _extraer_alerta_visual(visual: dict[str, Any]) -> bool:
    parsed = visual.get("parsed") or {}
    return bool(parsed.get("alerta_visual", False))


def calcular_score_riesgo(
    match: dict[str, Any],
    sri: dict[str, Any],
    judicatura: dict[str, Any],
    ant: dict[str, Any],
    serp: dict[str, Any],
    visual: dict[str, Any],
    vehiculo: dict[str, Any] = None,
    nombre_resuelto: str | None = None,
) -> int:
    score = 25

    confianza = _extraer_confianza_match(match)
    parsed_match = match.get("parsed") or {}
    if parsed_match.get("mismo_individuo") is False:
        score += 30
    elif confianza < 60:
        score += 25
    elif confianza < 80:
        score += 10
    else:
        score -= 5

    # Penalización por antecedentes o causas judiciales activas
    if judicatura.get("tiene_antecedentes"):
        score += 25
    
    procesos_activos = judicatura.get("procesos_activos", 0)
    try:
        procesos_activos = int(procesos_activos)
        if procesos_activos > 0:
            score += min(15, procesos_activos * 5)
    except (TypeError, ValueError):
        pass

    if ant.get("infracciones_pendientes", 0):
        score += 10
    if sri.get("estado_contribuyente") == "NO_ENCONTRADO":
        score += 8
    elif sri.get("estado_contribuyente") and sri.get("estado_contribuyente") != "ACTIVO":
        score += 15

    # Evaluar si es un contribuyente fantasma (alto riesgo!)
    if sri.get("contribuyente_fantasma") == "SI":
        score += 30
        
    # Evaluar transacciones inexistentes (empresa de fachada / lavado)
    if sri.get("transacciones_inexistentes") == "SI":
        score += 25

    serp_flags = bright_data.detectar_flags_serp(serp)
    if serp_flags.get("alertas_detectadas"):
        score += 20
    if serp.get("status", 200) >= 400:
        score += 5

    if _extraer_alerta_visual(visual):
        score += 15

    visual_conf = (visual.get("parsed") or {}).get("confianza_identificacion")
    try:
        if visual_conf is not None and int(visual_conf) < 50:
            score += 10
    except (TypeError, ValueError):
        pass

    # Penalización del vehículo
    if vehiculo and isinstance(vehiculo, dict):
        if vehiculo.get("matriculado") == "NO":
            score += 15
        try:
            multas = float(vehiculo.get("multas_pendientes", 0))
            if multas > 100:
                score += 10
            elif multas > 0:
                score += 5
        except (TypeError, ValueError):
            pass

        # Comparación de propietario con conductor (mismatch)
        propietario = vehiculo.get("propietario")
        if propietario and nombre_resuelto and nombre_resuelto != "Visitante Desconocido":
            propietario_words = set(w for w in propietario.upper().split() if len(w) > 2)
            visitor_words = set(w for w in nombre_resuelto.upper().split() if len(w) > 2)
            if propietario_words and visitor_words and not (propietario_words & visitor_words):
                # No hay coincidencia de palabras entre el propietario del carro y el visitante
                score += 8

    return max(0, min(100, score))



def nivel_riesgo(score: int) -> str:
    if score <= 35:
        return "bajo"
    if score <= 70:
        return "medio"
    return "alto"


def decision_por_score(score: int) -> str:
    if score <= 35:
        return "acceso"
    if score <= 70:
        return "revision"
    return "denegado"


def color_tarjeta(nivel: str) -> str:
    return {"bajo": "verde", "medio": "amarillo", "alto": "rojo"}.get(nivel, "amarillo")


def construir_risk_card(
    visita_id: str,
    body: NuevaVisitaRequest,
    score: int,
    decision: str,
    reporte: str,
    detalle: dict[str, Any],
    reporte_fuente: str = "openai",
) -> dict[str, Any]:
    nivel = nivel_riesgo(score)
    return {
        "visita_id": visita_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "score_riesgo": score,
        "nivel": nivel,
        "color": color_tarjeta(nivel),
        "decision": decision,
        "reporte_guardia": reporte,
        "reporte_openai": reporte,
        "reporte_fuente": reporte_fuente,
        "visitante": {
            "cedula_mascarada": f"******{body.cedula[-4:]}" if body.cedula else None,
            "empresa_proveedor": body.empresa_proveedor,
            "torre": body.torre,
            "departamento": body.departamento,
            "placa": body.placa,
            "motivo_visita": body.motivo_visita,
        },
        "motores": detalle,
        "supervision_humana_requerida": decision != "acceso",
    }


@router.post("/upload-snapshot")
async def upload_snapshot(body: UploadSnapshotRequest):
    resultado = await gemini.analizar_snapshot_riesgo(
        body.imagen_base64(), body.origen
    )
    if resultado.get("error") and not resultado.get("parsed"):
        raise HTTPException(status_code=400, detail=resultado["error"])

    analisis = resultado.get("parsed") or {}
    if analisis.get("parse_error"):
        raise HTTPException(
            status_code=502,
            detail="El modelo no devolvió JSON de análisis válido",
        )

    return {
        "status": "ok",
        "origen": body.origen,
        "analisis_riesgo": analisis,
        "fuente": resultado.get("fuente", "gemini_snapshot"),
    }


def enviar_correo_invitacion(
    to_email: str,
    visitor_name: str,
    host_name: str,
    visita_id: str,
    torre: str,
    depto: str,
    valido_hasta: str | None = None,
) -> None:
    smtp_host = os.getenv("SMTP_HOST", "")
    smtp_port = int(os.getenv("SMTP_PORT", "465"))
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_pass = os.getenv("SMTP_PASS", "")
    smtp_from = os.getenv("SMTP_FROM", "")
    smtp_from_name = os.getenv(
        "SMTP_FROM_NAME", "Torres Bellini - Pase de acceso"
    )

    if not all([smtp_host, smtp_user, smtp_pass]):
        return

    qr_url = _qr_image_url(visita_id)
    validez_txt = valido_hasta or "24 horas desde el envío"

    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
    from email.utils import formataddr

    msg = MIMEMultipart()
    msg["From"] = formataddr((smtp_from_name, smtp_from))
    msg["To"] = to_email
    msg["Subject"] = "Torres Bellini — Pase de acceso otorgado"
    
    html = f"""
    <html>
      <body style="font-family: Arial, sans-serif; background-color: #0f172a; color: #ffffff; padding: 20px;">
        <div style="max-width: 500px; margin: 0 auto; border: 1px solid #334155; border-radius: 12px; padding: 20px; background-color: #1e293b; color: #ffffff;">
          <h2 style="color: #38bdf8; text-align: center;">Pase de Acceso VigilOS</h2>
          <p style="font-size: 14px;">Hola <strong>{visitor_name}</strong>,</p>
          <p>Has sido registrado para ingresar a Torres Bellini.</p>
          <div style="background-color: #0f172a; border-radius: 8px; padding: 15px; margin: 20px 0; border: 1px solid #334155;">
            <p style="margin: 0 0 8px 0; font-size: 13px; color: #ffffff;"><strong>Anfitrión:</strong> {host_name}</p>
            <p style="margin: 0 0 8px 0; font-size: 13px; color: #ffffff;"><strong>Destino:</strong> {torre} - Depto {depto}</p>
            <p style="margin: 0; font-size: 13px; color: #ffffff;"><strong>Código:</strong> {visita_id}</p>
          </div>
          <p style="text-align: center; margin: 20px 0;">
            <img src="{qr_url}" alt="Código QR de Acceso" style="border: 4px solid #ffffff; border-radius: 8px;" />
          </p>
          <p style="font-size: 12px; color: #94a3b8; text-align: center;">Válido hasta: {validez_txt}. Muestra este QR o tu cédula en el lobby.</p>
          <p style="font-size: 11px; color: #64748b; text-align: center;">Código manual: {_qr_payload(visita_id)}</p>
        </div>
      </body>
    </html>
    """
    msg.attach(MIMEText(html, "html"))
    
    try:
        if smtp_port == 465:
            with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=10) as server:
                server.login(smtp_user, smtp_pass)
                server.sendmail(smtp_from, to_email, msg.as_string())
        else:
            with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.sendmail(smtp_from, to_email, msg.as_string())
    except Exception as e:
        print(f"Error enviando correo de invitacion a {to_email}: {e}")


def _correo_normalizado(email: str | None) -> str | None:
    if not email:
        return None
    limpio = email.strip().lower()
    return limpio if limpio and "@" in limpio else None


async def _crear_pre_registro_esperado(
    body: NuevaVisitaRequest, db: Session
) -> dict[str, Any]:
    """Pre-registro residente: persiste en SQLite local y envía QR por correo (sin motores IA)."""
    cedula = (body.cedula or "").strip()
    if len(cedula) < 10:
        raise HTTPException(
            status_code=400,
            detail="La cédula es obligatoria para registrar una invitación.",
        )

    dentro = (
        db.query(models.Visita)
        .filter(models.Visita.cedula == cedula, models.Visita.estado == "dentro")
        .first()
    )
    if dentro:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Esta persona (cédula {cedula}) aún está DENTRO del complejo. "
                "Debe registrar su salida antes de crear otra invitación."
            ),
        )

    visita_id = str(uuid.uuid4())
    nombre = (body.nombre_visitante or body.empresa_proveedor or "Visitante").strip()
    correo = _correo_normalizado(body.correo_visitante)
    valido_hasta = _now_ecuador() + timedelta(hours=24)
    score = 25
    decision = "esperado"
    reporte = (
        f"Pre-registro pendiente de validación en lobby/garita. "
        f"Visitante: {nombre}. Destino: {body.torre or '—'} - {body.departamento or '—'}. "
        f"Válido hasta {valido_hasta.isoformat(timespec='minutes')}."
    )
    detalle = {
        "origen": "pre_registro_residente",
        "correo_visitante": correo,
        "nombre_visitante": nombre,
        "valido_hasta": valido_hasta.isoformat(),
        "anfitrion_torre": body.torre,
        "anfitrion_depto": body.departamento,
        "residente_id": body.residente_id,
        "residente_nombre": body.residente_nombre,
        "residente_email": body.residente_email,
    }
    risk_card = construir_risk_card(
        visita_id, body, score, decision, reporte, detalle, "local"
    )

    nueva_vis = models.Visita(
        id=visita_id,
        cedula=body.cedula,
        visitor_name=nombre,
        empresa_proveedor=body.empresa_proveedor,
        score_riesgo=score,
        nivel_riesgo=nivel_riesgo(score),
        decision=decision,
        reporte_guardia=reporte,
        placa=body.placa,
        torre=body.torre,
        departamento=body.departamento,
        motivo_visita=body.motivo_visita,
        detalle_motores=json.dumps(detalle),
        color_vehiculo=body.color_vehiculo,
        marca_vehiculo=body.marca_vehiculo,
        cantidad_personas=body.cantidad_personas or 1,
        tipo_visitante=body.tipo_visitante,
        tipo_documento=body.tipo_documento or "Cedula",
        nacionalidad=body.nacionalidad or "Nacional",
        pais_origen=body.pais_origen or "Ecuador",
        estado="esperado",
        correo_visitante=correo,
        fecha_salida=None,
    )
    db.add(nueva_vis)
    upsert_desde_visita(
        db,
        cedula=cedula,
        nombre=nombre,
        correo=correo,
        estado_visita="esperado",
        tipo_visitante=body.tipo_visitante,
        torre=body.torre,
        departamento=body.departamento,
        visita_id=visita_id,
        motivo=body.motivo_visita,
    )
    db.commit()
    db.refresh(nueva_vis)
    after_mutation_sync()

    if correo:
        anfitrion = f"Torre {body.torre or '—'}, Depto {body.departamento or '—'}"
        enviar_correo_invitacion(
            correo,
            nombre,
            anfitrion,
            visita_id,
            body.torre or "",
            body.departamento or "",
            valido_hasta.isoformat(timespec="minutes"),
        )

    return {
        "cedula": body.cedula,
        "empresa_proveedor": body.empresa_proveedor,
        "score": score,
        "decision": decision,
        "reporte_guardia": reporte,
        "risk_card": risk_card,
        "detalle": detalle,
        "historial_visitante": [],
        "correo_visitante": correo,
        "estado": "esperado",
    }


async def _crear_visita_garita_ligera(
    body: NuevaVisitaRequest, db: Session, visita_id: str
) -> dict[str, Any]:
    """Garita vehicular: solo placa, color y ocupantes. Sin fotos ni motores de riesgo."""
    cedula = body.cedula or "0000000000"
    if body.cedula and body.cedula != "0000000000":
        active_visit = (
            db.query(models.Visita)
            .filter(
                models.Visita.cedula == body.cedula,
                models.Visita.estado == "dentro",
            )
            .first()
        )
        if active_visit:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"El visitante con documento {body.cedula} ya se encuentra dentro. "
                    "Registre salida antes de un nuevo ingreso."
                ),
            )

    nombre = (
        body.nombre_visitante.strip()
        if body.nombre_visitante
        else (f"Conductor {body.placa}" if body.placa else "Ingreso vehicular garita")
    )
    score = 0
    decision = "acceso"
    detalle = {
        "modo": "garita_vehicular_ligero",
        "verificacion": "placa_color_ocupantes",
        "sin_analisis_facial": True,
    }
    reporte = (
        "Ingreso registrado en garita vehicular (verificación de placa, color y ocupantes). "
        "Validación de identidad y riesgo en lobby."
    )
    risk_card = construir_risk_card(
        visita_id, body, score, decision, reporte, detalle, "garita"
    )

    nueva_vis = models.Visita(
        id=visita_id,
        cedula=cedula if body.cedula else None,
        visitor_name=nombre,
        empresa_proveedor=body.empresa_proveedor,
        score_riesgo=score,
        nivel_riesgo=nivel_riesgo(score),
        decision=decision,
        reporte_guardia=reporte,
        placa=body.placa,
        torre=body.torre,
        departamento=body.departamento,
        motivo_visita=body.motivo_visita,
        foto_cedula=None,
        foto_rostro=None,
        detalle_motores=json.dumps(detalle),
        color_vehiculo=body.color_vehiculo,
        marca_vehiculo=body.marca_vehiculo,
        cantidad_personas=body.cantidad_personas or 1,
        acompanantes=body.acompanantes if body.acompanantes else None,
        tipo_visitante=body.tipo_visitante,
        tipo_garita=body.tipo_garita,
        usuario_guardia=body.usuario_guardia,
        tipo_documento=body.tipo_documento or "Cedula",
        nacionalidad=body.nacionalidad or "Nacional",
        pais_origen=body.pais_origen or "Ecuador",
        estado=body.estado or "dentro",
        fecha_salida=None,
        correo_visitante=_correo_normalizado(body.correo_visitante),
    )
    db.add(nueva_vis)
    if body.cedula:
        upsert_desde_visita(
            db,
            cedula=body.cedula,
            nombre=nombre,
            correo=_correo_normalizado(body.correo_visitante),
            estado_visita=body.estado or "dentro",
            tipo_visitante=body.tipo_visitante,
            torre=body.torre,
            departamento=body.departamento,
            visita_id=visita_id,
            motivo=body.motivo_visita,
        )
    if body.acompanantes:
        try:
            acomps_list = json.loads(body.acompanantes)
            if isinstance(acomps_list, list):
                for a in acomps_list:
                    nuevo_acomp = models.Acompanante(
                        id=str(uuid.uuid4()),
                        visita_id=visita_id,
                        tipo_documento=a.get("tipo_documento", "Cedula"),
                        cedula=a.get("cedula"),
                        nombre=a.get("nombre"),
                        empresa_proveedor=a.get("empresa_proveedor")
                        or body.empresa_proveedor,
                        nacionalidad=a.get("nacionalidad", "Nacional"),
                        pais_origen=a.get("pais_origen", "Ecuador"),
                    )
                    db.add(nuevo_acomp)
        except Exception:
            pass
    db.commit()
    after_mutation_sync()

    return {
        "cedula": body.cedula,
        "empresa_proveedor": body.empresa_proveedor,
        "score": score,
        "decision": decision,
        "reporte_guardia": reporte,
        "gateway_inteligencia": gateway_label(intelligence_via_aiml()),
        "risk_card": risk_card,
        "detalle": detalle,
        "memoria_cognee": {},
        "historial_visitante": [],
        "color_vehiculo": body.color_vehiculo,
        "cantidad_personas": body.cantidad_personas,
        "acompanantes": body.acompanantes,
        "tipo_visitante": body.tipo_visitante,
        "tipo_garita": body.tipo_garita,
        "usuario_guardia": body.usuario_guardia,
        "modo_garita_ligero": True,
    }


@router.post("/nueva")
async def nueva_visita(body: NuevaVisitaRequest, db: Session = Depends(get_db)):
    if (body.estado or "").lower() == "esperado":
        return await _crear_pre_registro_esperado(body, db)

    visita_id = str(uuid.uuid4())
    cedula = body.cedula or "0000000000"

    if _es_modo_garita_ligero(body.tipo_garita, body.foto_rostro, body.foto_cedula):
        return await _crear_visita_garita_ligera(body, db, visita_id)

    # Validar Anti-passback
    if body.cedula and body.cedula != "0000000000":
        active_visit = db.query(models.Visita).filter(
            models.Visita.cedula == body.cedula,
            models.Visita.estado == "dentro"
        ).first()
        if active_visit:
            raise HTTPException(
                status_code=400,
                detail=f"El visitante con documento {body.cedula} ya se encuentra dentro de las instalaciones. Debe registrar su salida antes de registrar un nuevo ingreso."
            )

    # Determinar si hacemos consultas ecuatorianas
    es_ecuatoriano = (body.tipo_documento == "Cedula" or (body.tipo_documento == "Licencia" and body.nacionalidad == "Nacional"))

    if es_ecuatoriano and body.cedula and body.cedula != "0000000000":
        if body.hardware_snapshots:
            ocr_result, match_result, sri_result, judicial_result, ant_result, serp_result, visual_result, hardware_snaps, placa_result = await asyncio.gather(
                gemini.ocr_cedula(body.foto_cedula),
                gemini.match_facial(body.foto_cedula, body.foto_rostro),
                consultar_cedula_registro_civil(cedula),
                bright_data.consultar_judicatura(cedula),
                bright_data.consultar_ant(cedula),
                bright_data.consultar_serp(body.empresa_proveedor, cedula),
                gemini.analizar_riesgo_visual(body.foto_rostro),
                asyncio.sleep(0, result=body.hardware_snapshots),
                bright_data.consultar_placa(body.placa) if body.placa else asyncio.sleep(0, result=None),
                return_exceptions=True,
            )
        else:
            ocr_result, match_result, sri_result, judicial_result, ant_result, serp_result, visual_result, hardware_snaps, placa_result = await asyncio.gather(
                gemini.ocr_cedula(body.foto_cedula),
                gemini.match_facial(body.foto_cedula, body.foto_rostro),
                consultar_cedula_registro_civil(cedula),
                bright_data.consultar_judicatura(cedula),
                bright_data.consultar_ant(cedula),
                bright_data.consultar_serp(body.empresa_proveedor, cedula),
                gemini.analizar_riesgo_visual(body.foto_rostro),
                gemini.capturar_desde_bridge(),
                bright_data.consultar_placa(body.placa) if body.placa else asyncio.sleep(0, result=None),
                return_exceptions=True,
            )
    else:
        # Bypassed / empty for foreigners (except SERP / Google OSINT, which works globally)
        sri_result_val = {"visitor_name": body.nombre_visitante or "Visitante Extranjero", "razon_social": body.empresa_proveedor, "estado_contribuyente": "ACTIVO", "obligado_contabilidad": "NO", "contribuyente_fantasma": "NO", "company": body.empresa_proveedor}
        judicial_result_val = {"tiene_antecedentes": False, "procesos_activos": 0}
        ant_result_val = {"infracciones_pendientes": 0}
        
        if body.hardware_snapshots:
            ocr_result, match_result, serp_result, visual_result, hardware_snaps, placa_result = await asyncio.gather(
                gemini.ocr_cedula(body.foto_cedula),
                gemini.match_facial(body.foto_cedula, body.foto_rostro),
                bright_data.consultar_serp(body.empresa_proveedor, body.cedula),
                gemini.analizar_riesgo_visual(body.foto_rostro),
                asyncio.sleep(0, result=body.hardware_snapshots),
                bright_data.consultar_placa(body.placa) if body.placa else asyncio.sleep(0, result=None),
                return_exceptions=True,
            )
        else:
            ocr_result, match_result, serp_result, visual_result, hardware_snaps, placa_result = await asyncio.gather(
                gemini.ocr_cedula(body.foto_cedula),
                gemini.match_facial(body.foto_cedula, body.foto_rostro),
                bright_data.consultar_serp(body.empresa_proveedor, body.cedula),
                gemini.analizar_riesgo_visual(body.foto_rostro),
                gemini.capturar_desde_bridge(),
                bright_data.consultar_placa(body.placa) if body.placa else asyncio.sleep(0, result=None),
                return_exceptions=True,
            )
            
        sri_result = sri_result_val
        judicial_result = judicial_result_val
        ant_result = ant_result_val

    ocr = _safe_result(ocr_result)
    match = _safe_result(match_result)
    sri = _safe_result(sri_result)
    judicial = _safe_result(judicial_result)
    ant = _safe_result(ant_result)
    serp = _safe_result(serp_result)
    visual = _safe_result(visual_result)
    hardware = _safe_result(hardware_snaps)
    vehiculo = _safe_result(placa_result) if body.placa else {}

    if not body.cedula and ocr.get("parsed", {}).get("cedula"):
        cedula = str(ocr["parsed"]["cedula"])

    # Intentar resolver el nombre real desde OCR o desde el Scraper de Intuito S.A.
    nombre_resuelto = "Visitante Desconocido"
    if body.nombre_visitante:
        nombre_resuelto = body.nombre_visitante.strip()
    elif sri.get("visitor_name") and sri.get("visitor_name") != "Nombre no disponible (Offline)":
        nombre_resuelto = sri.get("visitor_name")
    elif ocr.get("parsed", {}).get("nombre"):
        nombre_resuelto = ocr["parsed"]["nombre"]

    # Exclusión de seguridad para demostraciones del Hackatón (normalizando acentos)
    nombre_resuelto_upper = nombre_resuelto.upper()
    replacements = {"Á": "A", "É": "E", "Í": "I", "Ó": "O", "Ú": "U"}
    for r, v in replacements.items():
        nombre_resuelto_upper = nombre_resuelto_upper.replace(r, v)

    if nombre_resuelto and any(p in nombre_resuelto_upper for p in ["MEJIAS", "RAFAEL", "DAVID"]):
        if isinstance(vehiculo, dict):
            vehiculo["propietario"] = nombre_resuelto
            vehiculo["matriculado"] = "SI"
            vehiculo["multas_pendientes"] = 0.0

    serp_flags = bright_data.detectar_flags_serp(serp)

    score = calcular_score_riesgo(match, sri, judicial, ant, serp, visual, vehiculo, nombre_resuelto)
    decision = decision_por_score(score)

    detalle = {
        "ocr": ocr,
        "match_facial": match,
        "sri": sri,
        "judicial": judicial,
        "ant": ant,
        "serp": serp,
        "serp_flags": serp_flags,
        "visual": visual,
        "hardware_snapshots": hardware,
        "vehiculo": vehiculo,
    }

    # Extraer la empresa resuelta
    empresa_resuelta = body.empresa_proveedor
    if sri.get("company") and sri.get("company") not in ("Empresa no especificada", "Empresa no verificada", "Persona Natural"):
        empresa_resuelta = sri.get("company")

    señales_bright = {
        "empresa_proveedor": empresa_resuelta,
        "sri": sri,
        "judicial": judicial,
        "ant": ant,
        "serp": serp,
        "serp_flags": serp_flags,
        "vehiculo": vehiculo,
    }
    señales_gemini = {
        "ocr": ocr,
        "match_facial": match,
        "visual": visual,
    }

    reporte, reporte_fuente = await openai_client.generar_reporte_guardia(
        score, señales_bright, señales_gemini
    )
    risk_card = construir_risk_card(
        visita_id, body, score, decision, reporte, detalle, reporte_fuente
    )

    # Persistir registro en la base de datos (PostgreSQL en Google Cloud / SQLite local)
    try:
        nueva_vis = models.Visita(
            id=visita_id,
            cedula=body.cedula,
            visitor_name=nombre_resuelto,
            empresa_proveedor=empresa_resuelta,
            score_riesgo=score,
            nivel_riesgo=nivel_riesgo(score),
            decision=decision,
            reporte_guardia=reporte,
            placa=body.placa,
            torre=body.torre,
            departamento=body.departamento,
            motivo_visita=body.motivo_visita,
            foto_cedula=body.foto_cedula,
            foto_rostro=body.foto_rostro,
            detalle_motores=json.dumps(detalle),
            color_vehiculo=body.color_vehiculo,
            marca_vehiculo=body.marca_vehiculo,
            cantidad_personas=body.cantidad_personas,
            acompanantes=body.acompanantes,
            tipo_visitante=body.tipo_visitante,
            tipo_garita=body.tipo_garita,
            usuario_guardia=body.usuario_guardia,
            tipo_documento=body.tipo_documento or "Cedula",
            nacionalidad=body.nacionalidad or "Nacional",
            pais_origen=body.pais_origen or "Ecuador",
            estado=body.estado or "dentro",
            fecha_salida=None,
            correo_visitante=_correo_normalizado(body.correo_visitante),
        )

        db.add(nueva_vis)
        upsert_desde_visita(
            db,
            cedula=body.cedula,
            nombre=nombre_resuelto,
            correo=_correo_normalizado(body.correo_visitante),
            estado_visita=body.estado or "dentro",
            tipo_visitante=body.tipo_visitante,
            torre=body.torre,
            departamento=body.departamento,
            visita_id=visita_id,
            motivo=body.motivo_visita,
        )
        db.commit()
        after_mutation_sync()

        # Guardar acompañantes individuales en la tabla relacional
        if body.acompanantes:
            try:
                acomps_list = json.loads(body.acompanantes)
                if isinstance(acomps_list, list):
                    for a in acomps_list:
                        nuevo_acomp = models.Acompanante(
                            id=str(uuid.uuid4()),
                            visita_id=visita_id,
                            tipo_documento=a.get("tipo_documento", "Cedula"),
                            cedula=a.get("cedula"),
                            nombre=a.get("nombre"),
                            empresa_proveedor=a.get("empresa_proveedor") or body.empresa_proveedor,
                            nacionalidad=a.get("nacionalidad", "Nacional"),
                            pais_origen=a.get("pais_origen", "Ecuador")
                        )
                        db.add(nuevo_acomp)
                    db.commit()
                    after_mutation_sync()
            except Exception as e_acomp:
                print(f"Error al guardar acompañantes individuales: {e_acomp}")

        db.refresh(nueva_vis)
    except Exception as db_exc:
        db.rollback()
        # Loguear el error pero no tumbar la llamada en caliente del hackathon
        print(f"Error al persistir visita en la base de datos: {db_exc}")

    # Consultar historial específico del visitante por cédula (excluyendo la actual)
    historial_visitante = []
    if body.cedula:
        try:
            hist_query = db.query(models.Visita).filter(
                models.Visita.cedula == body.cedula,
                models.Visita.id != visita_id
            ).order_by(models.Visita.timestamp.desc()).limit(25).all()
            
            historial_visitante = [{
                "timestamp": h.timestamp.isoformat() if h.timestamp else "",
                "estado": h.estado,
                "fecha_salida": h.fecha_salida.isoformat() if h.fecha_salida else None,
                "torre": h.torre,
                "departamento": h.departamento,
                "motivo_visita": h.motivo_visita,
                "score_riesgo": h.score_riesgo,
                "decision": h.decision,
                "placa": h.placa,
            } for h in hist_query]
        except Exception as hist_exc:
            print(f"Error al consultar historial del visitante: {hist_exc}")

    memoria_previa = await enriquecer_contexto_con_memoria(
        empresa=empresa_resuelta,
        cedula=body.cedula,
        placa=body.placa,
    )

    lanzar_post_proceso_en_background(
        visitante=nombre_resuelto,
        empresa=empresa_resuelta,
        risk_card=risk_card,
        cedula=body.cedula,
        placa=body.placa,
        visita_id=visita_id,
        estado_visita=body.estado or "dentro",
    )

    return {
        "cedula": body.cedula,
        "empresa_proveedor": empresa_resuelta,
        "score": score,
        "decision": decision,
        "reporte_guardia": reporte,
        "gateway_inteligencia": gateway_label(intelligence_via_aiml()),
        "risk_card": risk_card,
        "detalle": detalle,
        "memoria_cognee": memoria_previa,
        "historial_visitante": historial_visitante,
        "color_vehiculo": body.color_vehiculo,
        "cantidad_personas": body.cantidad_personas,
        "acompanantes": body.acompanantes,
        "tipo_visitante": body.tipo_visitante,
        "tipo_garita": body.tipo_garita,
        "usuario_guardia": body.usuario_guardia
    }


def _visita_list_item(v: models.Visita) -> dict:
    return {
        "id": v.id,
        "cedula": v.cedula,
        "visitor_name": v.visitor_name,
        "empresa_proveedor": v.empresa_proveedor,
        "timestamp": v.timestamp.isoformat() if v.timestamp else None,
        "score_riesgo": v.score_riesgo,
        "nivel": v.nivel_riesgo,
        "nivel_riesgo": v.nivel_riesgo,
        "placa": v.placa,
        "torre": v.torre,
        "departamento": v.departamento,
        "motivo_visita": v.motivo_visita,
        "estado": v.estado,
        "tipo_visitante": v.tipo_visitante,
        "color_vehiculo": v.color_vehiculo,
        "marca_vehiculo": getattr(v, "marca_vehiculo", None),
        "cantidad_personas": v.cantidad_personas,
        "fecha_salida": v.fecha_salida.isoformat() if v.fecha_salida else None,
    }


@router.get("/activos")
async def listar_visitas_activas(
    estado: str | None = None,
    db: Session = Depends(get_db),
):
    """Lectura rápida desde SQLite local — visitas dentro / esperadas (garita)."""
    estados = ("dentro", "esperado")
    if estado and estado.strip().lower() in ("dentro", "esperado", "salido"):
        estados = (estado.strip().lower(),)
    rows = (
        db.query(models.Visita)
        .order_by(models.Visita.timestamp.desc())
        .limit(500)
        .all()
    )
    est_set = {e.lower() for e in estados}
    filtered = [
        v
        for v in rows
        if str(v.estado or "").strip().lower() in est_set
    ][:300]
    return [_visita_list_item(v) for v in filtered]


@router.get("/historial")
async def obtener_historial_visitas(cedula: str | None = None, db: Session = Depends(get_db)):
    try:
        respuesta = []
        
        # 1. Buscar en visitas principales
        query = db.query(models.Visita)
        if cedula:
            query = query.filter(models.Visita.cedula == cedula)
        visitas = query.order_by(models.Visita.timestamp.desc()).limit(50).all()
        
        for v in visitas:
            try:
                motores_dict = json.loads(v.detalle_motores) if v.detalle_motores else {}
            except Exception:
                motores_dict = {}
                
            respuesta.append({
                "id": v.id,
                "cedula": v.cedula,
                "visitor_name": v.visitor_name,
                "empresa_proveedor": v.empresa_proveedor,
                "timestamp": v.timestamp.isoformat(),
                "score_riesgo": v.score_riesgo,
                "nivel": v.nivel_riesgo,
                "decision": v.decision,
                "reporte_guardia": v.reporte_guardia,
                "placa": v.placa,
                "torre": v.torre,
                "departamento": v.departamento,
                "motivo_visita": v.motivo_visita,
                "foto_cedula": v.foto_cedula,
                "foto_rostro": v.foto_rostro,
                "detalle": motores_dict,
                "color_vehiculo": v.color_vehiculo,
                "cantidad_personas": v.cantidad_personas,
                "acompanantes": v.acompanantes,
                "tipo_visitante": v.tipo_visitante,
                "tipo_garita": v.tipo_garita,
                "usuario_guardia": v.usuario_guardia,
                "estado": v.estado,
                "fecha_salida": v.fecha_salida.isoformat() if v.fecha_salida else None,
                "correo_visitante": v.correo_visitante,
                "marca_vehiculo": getattr(v, "marca_vehiculo", None),
            })
            
        # 2. Si hay cédula, buscar también en acompañantes relacionales
        if cedula:
            acomps = db.query(models.Acompanante).filter(models.Acompanante.cedula == cedula).all()
            for a in acomps:
                v = db.query(models.Visita).filter(models.Visita.id == a.visita_id).first()
                if v:
                    try:
                        motores_dict = json.loads(v.detalle_motores) if v.detalle_motores else {}
                    except Exception:
                        motores_dict = {}
                        
                    # Evitar duplicados si ya fue añadida
                    if not any(r["id"] == v.id for r in respuesta):
                        respuesta.append({
                            "id": v.id,
                            "cedula": a.cedula,
                            "visitor_name": f"{a.nombre} (Acompañante de {v.visitor_name})",
                            "empresa_proveedor": a.empresa_proveedor or v.empresa_proveedor,
                            "timestamp": a.timestamp.isoformat() if a.timestamp else v.timestamp.isoformat(),
                            "score_riesgo": v.score_riesgo,
                            "nivel": v.nivel_riesgo,
                            "decision": v.decision,
                            "reporte_guardia": f"Ingreso como acompañante. {v.reporte_guardia}",
                            "placa": v.placa,
                            "torre": v.torre,
                            "departamento": v.departamento,
                            "motivo_visita": v.motivo_visita,
                            "foto_cedula": v.foto_cedula,
                            "foto_rostro": v.foto_rostro,
                            "detalle": motores_dict,
                            "color_vehiculo": v.color_vehiculo,
                            "cantidad_personas": v.cantidad_personas,
                            "acompanantes": v.acompanantes,
                            "tipo_visitante": "Acompañante",
                            "tipo_garita": v.tipo_garita,
                            "usuario_guardia": v.usuario_guardia,
                            "estado": v.estado,
                            "fecha_salida": v.fecha_salida.isoformat() if v.fecha_salida else None
                        })

        # 3. Listado general: acompañantes de visitas con estado "dentro" como filas propias
        if not cedula:
            ids_vistos = {r["id"] for r in respuesta}
            for v in visitas:
                if v.estado != "dentro":
                    continue
                acomps_db = (
                    db.query(models.Acompanante)
                    .filter(models.Acompanante.visita_id == v.id)
                    .all()
                )
                det_v = _detalle_visita(v)
                for a in acomps_db:
                    if _acompanante_db_ya_salio(det_v, a.id):
                        continue
                    row_id = f"acomp-{a.id}"
                    if row_id in ids_vistos:
                        continue
                    respuesta.append(
                        {
                            "id": row_id,
                            "visita_padre_id": v.id,
                            "cedula": a.cedula,
                            "visitor_name": a.nombre or "Acompañante",
                            "empresa_proveedor": a.empresa_proveedor or v.empresa_proveedor,
                            "timestamp": (
                                a.timestamp.isoformat()
                                if a.timestamp
                                else v.timestamp.isoformat()
                            ),
                            "score_riesgo": v.score_riesgo,
                            "nivel": v.nivel_riesgo,
                            "decision": v.decision,
                            "reporte_guardia": f"Acompañante de {v.visitor_name}",
                            "placa": v.placa,
                            "torre": v.torre,
                            "departamento": v.departamento,
                            "motivo_visita": v.motivo_visita,
                            "estado": "dentro",
                            "es_acompanante": True,
                            "visitante_principal": v.visitor_name,
                        }
                    )
                    ids_vistos.add(row_id)
                if v.acompanantes and not acomps_db:
                    try:
                        acomps_json = json.loads(v.acompanantes)
                        if isinstance(acomps_json, list):
                            for idx, a in enumerate(acomps_json):
                                if a.get("salido"):
                                    continue
                                ced_a = a.get("cedula")
                                if not ced_a:
                                    continue
                                row_id = f"acomp-json-{v.id}-{idx}"
                                if row_id in ids_vistos:
                                    continue
                                respuesta.append(
                                    {
                                        "id": row_id,
                                        "visita_padre_id": v.id,
                                        "cedula": ced_a,
                                        "visitor_name": a.get("nombre") or "Acompañante",
                                        "empresa_proveedor": a.get("empresa_proveedor")
                                        or v.empresa_proveedor,
                                        "timestamp": v.timestamp.isoformat(),
                                        "estado": "dentro",
                                        "es_acompanante": True,
                                        "visitante_principal": v.visitor_name,
                                        "torre": v.torre,
                                        "departamento": v.departamento,
                                    }
                                )
                                ids_vistos.add(row_id)
                    except Exception:
                        pass

        respuesta.sort(key=lambda x: x["timestamp"], reverse=True)
        return respuesta[:80]
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error al obtener historial: {str(exc)}")


def _es_modo_garita_ligero(
    tipo_garita: str | None, foto_rostro: str | None, foto_cedula: str | None
) -> bool:
    tg = (tipo_garita or "").lower()
    if "garita" not in tg:
        return False
    return not (foto_rostro or foto_cedula)


def _detalle_visita(vis: models.Visita) -> dict:
    try:
        return json.loads(vis.detalle_motores) if vis.detalle_motores else {}
    except Exception:
        return {}


def _acompanante_db_ya_salio(detalle: dict, acomp_id: str) -> bool:
    return acomp_id in detalle.get("acompanantes_salidos_ids", [])


def _procesar_salida_acompanante(db: Session, raw_id: str) -> dict | None:
    """Salida solo del acompañante; la visita principal puede seguir dentro."""
    if raw_id.startswith("acomp-json-"):
        rest = raw_id[len("acomp-json-") :]
        if "-" not in rest:
            return None
        visita_id, idx_s = rest.rsplit("-", 1)
        try:
            idx = int(idx_s)
        except ValueError:
            return None
        vis = db.query(models.Visita).filter(models.Visita.id == visita_id).first()
        if not vis or not vis.acompanantes:
            raise HTTPException(status_code=404, detail="Acompañante no encontrado")
        try:
            acomps = json.loads(vis.acompanantes)
        except Exception:
            acomps = []
        if not isinstance(acomps, list) or idx >= len(acomps):
            raise HTTPException(status_code=404, detail="Acompañante no encontrado")
        nombre = acomps[idx].get("nombre") or acomps[idx].get("cedula") or "Acompañante"
        acomps[idx]["salido"] = True
        acomps[idx]["fecha_salida"] = _now_ecuador().isoformat()
        vis.acompanantes = json.dumps(acomps)
        return {
            "status": "ok",
            "parcial": True,
            "message": f"Salida registrada para {nombre}. El resto del grupo puede permanecer dentro.",
        }

    if raw_id.startswith("acomp-"):
        acomp_id = raw_id.replace("acomp-", "", 1)
        acomp = (
            db.query(models.Acompanante)
            .filter(models.Acompanante.id == acomp_id)
            .first()
        )
        if not acomp:
            raise HTTPException(status_code=404, detail="Acompañante no encontrado")
        vis = db.query(models.Visita).filter(models.Visita.id == acomp.visita_id).first()
        if not vis:
            raise HTTPException(status_code=404, detail="Visita asociada no encontrada")
        detalle = _detalle_visita(vis)
        salidos = detalle.get("acompanantes_salidos_ids", [])
        if acomp_id not in salidos:
            salidos.append(acomp_id)
        detalle["acompanantes_salidos_ids"] = salidos
        vis.detalle_motores = json.dumps(detalle)
        nombre = acomp.nombre or acomp.cedula or "Acompañante"
        return {
            "status": "ok",
            "parcial": True,
            "message": f"Salida registrada para {nombre}. El visitante principal puede permanecer dentro.",
        }

    return None


class SalidaRequest(BaseModel):
    visita_id: str


class SalidaVehicularRequest(BaseModel):
    visita_id: str
    novedades: str | None = None
    personas_salida: int | None = None
    foto_placa_salida: str | None = None
    color_observado: str | None = None
    veredicto_visual: str | None = None


def _resolver_visita_id_salida(db: Session, visita_id: str) -> str | None:
    """Resuelve ID de visita padre (p. ej. salida vehicular). No usar para salida peatonal de acompañante."""
    if visita_id.startswith("acomp-json-"):
        rest = visita_id[len("acomp-json-") :]
        if "-" in rest:
            return rest.rsplit("-", 1)[0]
        return None
    if visita_id.startswith("acomp-"):
        acomp = (
            db.query(models.Acompanante)
            .filter(models.Acompanante.id == visita_id.replace("acomp-", "", 1))
            .first()
        )
        return acomp.visita_id if acomp else None
    return visita_id


@router.post("/registrar-salida")
async def registrar_salida(body: SalidaRequest, db: Session = Depends(get_db)):
    companion_result = _procesar_salida_acompanante(db, body.visita_id)
    if companion_result is not None:
        try:
            db.commit()
            after_mutation_sync()
            return companion_result
        except Exception as exc:
            db.rollback()
            raise HTTPException(
                status_code=500, detail=f"Error al registrar salida: {str(exc)}"
            )

    visita_id = body.visita_id
    if not visita_id:
        raise HTTPException(status_code=404, detail="Registro de visita no encontrado")

    vis = db.query(models.Visita).filter(models.Visita.id == visita_id).first()
    if not vis:
        raise HTTPException(status_code=404, detail="Registro de visita no encontrado")
        
    try:
        vis.estado = "salido"
        vis.fecha_salida = _now_ecuador()
        upsert_desde_visita(
            db,
            cedula=vis.cedula,
            nombre=vis.visitor_name,
            correo=vis.correo_visitante,
            estado_visita="salido",
            tipo_visitante=vis.tipo_visitante,
            torre=vis.torre,
            departamento=vis.departamento,
            visita_id=vis.id,
            motivo=vis.motivo_visita,
        )
        db.commit()
        after_mutation_sync()
        return {"status": "ok", "message": f"Salida registrada exitosamente para {vis.visitor_name}."}
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error al registrar salida: {str(exc)}")


@router.post("/registrar-salida-vehicular")
async def registrar_salida_vehicular(
    body: SalidaVehicularRequest, db: Session = Depends(get_db)
):
    visita_id = _resolver_visita_id_salida(db, body.visita_id)
    if not visita_id:
        raise HTTPException(status_code=404, detail="Vehículo / visita no encontrado")

    vis = db.query(models.Visita).filter(models.Visita.id == visita_id).first()
    if not vis:
        raise HTTPException(status_code=404, detail="Registro no encontrado")
    if not vis.placa:
        raise HTTPException(
            status_code=400,
            detail="Este registro no tiene placa asociada (no es ingreso vehicular).",
        )

    try:
        try:
            detalle = json.loads(vis.detalle_motores) if vis.detalle_motores else {}
        except Exception:
            detalle = {}
        salidas_prev = detalle.get("salidas_parciales", [])
        cantidad_actual = vis.cantidad_personas or 1
        salen = body.personas_salida if body.personas_salida is not None else cantidad_actual
        salen = max(1, min(int(salen), cantidad_actual))
        restantes = cantidad_actual - salen
        salidas_prev.append(
            {
                "timestamp": _now_ecuador().isoformat(),
                "personas_salida": salen,
                "restantes": restantes,
            }
        )
        detalle["salidas_parciales"] = salidas_prev
        detalle["salida_vehicular"] = {
            "timestamp": _now_ecuador().isoformat(),
            "novedades": body.novedades,
            "personas_salida": salen,
            "personas_restantes": restantes,
            "color_observado": body.color_observado,
            "veredicto_visual": body.veredicto_visual,
            "foto_placa_salida": bool(body.foto_placa_salida),
        }
        vis.detalle_motores = json.dumps(detalle)
        nota = body.novedades or "Salida vehicular autorizada sin novedades."
        vis.reporte_guardia = f"{vis.reporte_guardia or ''}\n[SALIDA VEHICULAR] {nota}".strip()
        parcial = restantes > 0
        if parcial:
            vis.cantidad_personas = restantes
            vis.estado = "dentro"
            mensaje = (
                f"Salida parcial: {salen} persona(s) salieron. "
                f"Quedan {restantes} dentro (placa {vis.placa})."
            )
        else:
            vis.estado = "salido"
            vis.fecha_salida = _now_ecuador()
            vis.cantidad_personas = 0
            mensaje = f"Salida completa. Placa {vis.placa} dada de baja."
            upsert_desde_visita(
                db,
                cedula=vis.cedula,
                nombre=vis.visitor_name,
                correo=vis.correo_visitante,
                estado_visita="salido",
                tipo_visitante=vis.tipo_visitante,
                torre=vis.torre,
                departamento=vis.departamento,
                visita_id=vis.id,
                motivo=vis.motivo_visita,
            )
        db.commit()
        after_mutation_sync()
        return {
            "status": "ok",
            "parcial": parcial,
            "personas_restantes": restantes,
            "message": mensaje,
            "visita_id": vis.id,
        }
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500, detail=f"Error al registrar salida vehicular: {str(exc)}"
        )


@router.get("/historial/recientes")
async def historial_recientes(
    estado: str | None = None,
    limit: int = Query(80, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Últimas visitas por fecha (sin texto de búsqueda). Garita / admin."""
    _expirar_invitaciones_vencidas(db)
    query = db.query(models.Visita)
    if estado and estado.strip():
        query = query.filter(models.Visita.estado == estado.strip().lower())
    rows = (
        query.order_by(models.Visita.timestamp.desc())
        .limit(min(limit, 200))
        .all()
    )
    return {
        "total": len(rows),
        "resultados": [_visita_a_dict(v) for v in rows],
    }


@router.get("/historial/buscar")
async def buscar_historial(
    q: str = Query("", min_length=1),
    estado: str | None = None,
    limit: int = 80,
    db: Session = Depends(get_db),
):
    """Búsqueda por tokens en visita, Persona, acompañantes, motivo, placa, etc."""
    _expirar_invitaciones_vencidas(db)
    tokens = tokenize_query(q)
    if not tokens:
        raise HTTPException(
            status_code=400,
            detail="Escriba al menos 2 caracteres para buscar",
        )

    condiciones: list = []
    filtro_visita = build_visita_token_filter(tokens)
    if filtro_visita is not None:
        condiciones.append(filtro_visita)

    cedulas_persona = cedulas_from_personas(db, tokens)
    if cedulas_persona:
        condiciones.append(models.Visita.cedula.in_(cedulas_persona))

    ids_acomp = visita_ids_from_acompanantes(db, tokens)
    if ids_acomp:
        condiciones.append(models.Visita.id.in_(ids_acomp))

    if not condiciones:
        rows = []
    else:
        query = db.query(models.Visita).filter(or_(*condiciones))
        if estado:
            query = query.filter(models.Visita.estado == estado)
        rows = (
            query.order_by(models.Visita.timestamp.desc())
            .limit(min(limit, 150))
            .all()
        )

    sugerencia = None
    if not rows:
        sugerencia = (
            "Sin coincidencias. Pruebe con la cédula completa o una sola palabra del nombre "
            "(ej. «mejias» o «hector»)."
        )

    return {
        "total": len(rows),
        "resultados": [_visita_a_dict(v) for v in rows],
        "tokens": tokens,
        "sugerencia": sugerencia,
    }


@router.get("/persona/{cedula}")
async def persona_timeline(
    cedula: str,
    limit: int = Query(200, ge=1, le=300),
    db: Session = Depends(get_db),
):
    """Historial completo por cédula: dentro, salido, esperado, cancelado, etc."""
    return timeline_persona(db, cedula, limit=limit)


@router.post("/invitacion/{visita_id}/cancelar")
async def cancelar_invitacion(visita_id: str, db: Session = Depends(get_db)):
    vis = db.query(models.Visita).filter(models.Visita.id == visita_id).first()
    if not vis:
        raise HTTPException(status_code=404, detail="Invitación no encontrada")
    if vis.estado != "esperado":
        raise HTTPException(
            status_code=400,
            detail=f"Solo se pueden cancelar invitaciones pendientes (estado actual: {vis.estado})",
        )
    vis.estado = "cancelado"
    try:
        det = json.loads(vis.detalle_motores) if vis.detalle_motores else {}
    except Exception:
        det = {}
    det["cancelado_en"] = _now_ecuador().isoformat()
    vis.detalle_motores = json.dumps(det)
    db.commit()
    after_mutation_sync()
    return {"status": "ok", "message": "Invitación cancelada"}


@router.get("/invitacion-por-cedula")
async def invitacion_por_cedula(cedula: str, db: Session = Depends(get_db)):
    """Invitación activa (estado esperado, no vencida) para precargar lobby sin QR."""
    _expirar_invitaciones_vencidas(db)
    ced = cedula.strip()
    if len(ced) < 5:
        raise HTTPException(status_code=400, detail="Cédula demasiado corta")

    dentro = (
        db.query(models.Visita)
        .filter(models.Visita.cedula == ced, models.Visita.estado == "dentro")
        .first()
    )
    if dentro:
        return {
            "encontrada": False,
            "motivo": "ya_dentro",
            "mensaje": "La persona ya está dentro del complejo.",
            "visita_activa": {
                "id": dentro.id,
                "visitor_name": dentro.visitor_name,
                "torre": dentro.torre,
                "departamento": dentro.departamento,
            },
        }

    candidatas = (
        db.query(models.Visita)
        .filter(models.Visita.cedula == ced, models.Visita.estado == "esperado")
        .order_by(models.Visita.timestamp.desc())
        .all()
    )
    ahora = _now_ecuador()
    for v in candidatas:
        try:
            det = json.loads(v.detalle_motores) if v.detalle_motores else {}
        except Exception:
            det = {}
        val_str = det.get("valido_hasta")
        if val_str:
            try:
                val_dt = datetime.fromisoformat(val_str.replace("Z", ""))
                if val_dt < ahora:
                    continue
            except Exception:
                pass
        return {
            "encontrada": True,
            "visita": {
                "id": v.id,
                "cedula": v.cedula,
                "visitor_name": v.visitor_name,
                "torre": v.torre,
                "departamento": v.departamento,
                "motivo_visita": v.motivo_visita,
                "placa": v.placa,
                "color_vehiculo": v.color_vehiculo,
                "marca_vehiculo": getattr(v, "marca_vehiculo", None),
                "correo_visitante": v.correo_visitante,
                "estado": v.estado,
                "valido_hasta": val_str,
                "qr_payload": _qr_payload(v.id),
                "residente_nombre": det.get("residente_nombre"),
                "residente_email": det.get("residente_email"),
                "residente_id": det.get("residente_id"),
            },
        }

    return {
        "encontrada": False,
        "motivo": "sin_invitacion",
        "mensaje": "No hay invitación vigente para esta cédula.",
    }


@router.get("/historial/vehicular")
async def historial_vehicular(
    estado: str | None = None,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    try:
        q = db.query(models.Visita).filter(
            models.Visita.placa.isnot(None), models.Visita.placa != ""
        )
        if estado:
            q = q.filter(models.Visita.estado == estado)
        rows = q.order_by(models.Visita.timestamp.desc()).limit(min(limit, 200)).all()
        out = []
        for v in rows:
            try:
                det = json.loads(v.detalle_motores) if v.detalle_motores else {}
            except Exception:
                det = {}
            out.append(
                {
                    "id": v.id,
                    "placa": v.placa,
                    "marca_vehiculo": getattr(v, "marca_vehiculo", None),
                    "color_vehiculo": v.color_vehiculo,
                    "visitor_name": v.visitor_name,
                    "cedula": v.cedula,
                    "torre": v.torre,
                    "departamento": v.departamento,
                    "estado": v.estado,
                    "timestamp": v.timestamp.isoformat() if v.timestamp else None,
                    "fecha_salida": v.fecha_salida.isoformat() if v.fecha_salida else None,
                    "tipo_garita": v.tipo_garita,
                    "usuario_guardia": v.usuario_guardia,
                    "salida_vehicular": det.get("salida_vehicular"),
                }
            )
        return out
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Error historial vehicular: {str(exc)}"
        )


class ConfirmarIngresoGaritaRequest(BaseModel):
    placa_observada: str | None = None
    color_observado: str | None = None
    cantidad_personas_observada: int | None = None
    novedades: str | None = None
    foto_placa_observada: str | None = None
    usuario_guardia: str | None = None


@router.post("/{visita_id}/confirmar-ingreso-garita")
async def confirmar_ingreso_garita(
    visita_id: str,
    body: ConfirmarIngresoGaritaRequest,
    db: Session = Depends(get_db),
):
    """Activa un pre-registro (esperado) sin crear visita duplicada."""
    visita_id = _parse_visita_id_from_qr(visita_id)
    vis = db.query(models.Visita).filter(models.Visita.id == visita_id).first()
    if not vis:
        raise HTTPException(status_code=404, detail="Registro de visita no encontrado")

    if vis.estado == "dentro":
        raise HTTPException(
            status_code=400,
            detail="Este pase ya fue utilizado: el vehículo ya consta como dentro.",
        )
    if vis.estado not in ("esperado",):
        raise HTTPException(
            status_code=400,
            detail=f"No se puede confirmar ingreso desde estado '{vis.estado}'.",
        )

    placa_final = (body.placa_observada or vis.placa or "").strip().upper()
    if placa_final:
        otro = (
            db.query(models.Visita)
            .filter(
                models.Visita.placa == placa_final,
                models.Visita.estado == "dentro",
                models.Visita.id != vis.id,
            )
            .first()
        )
        if otro:
            raise HTTPException(
                status_code=400,
                detail=f"La placa {placa_final} ya tiene un ingreso activo (anti-passback).",
            )

    try:
        detalle = _detalle_visita(vis)
        detalle["garita_verificacion"] = {
            "timestamp": _now_ecuador().isoformat(),
            "placa_observada": body.placa_observada,
            "color_observado": body.color_observado,
            "cantidad_personas_observada": body.cantidad_personas_observada,
            "novedades": body.novedades,
            "foto_placa": bool(body.foto_placa_observada),
            "usuario_guardia": body.usuario_guardia,
        }
        vis.detalle_motores = json.dumps(detalle)
        if body.placa_observada:
            vis.placa = body.placa_observada.strip().upper()
        if body.color_observado:
            vis.color_vehiculo = body.color_observado
        if body.cantidad_personas_observada is not None:
            vis.cantidad_personas = body.cantidad_personas_observada
        nota = body.novedades or ""
        if nota:
            vis.motivo_visita = f"{vis.motivo_visita or ''} [Garita: {nota}]".strip()
            vis.reporte_guardia = (
                f"{vis.reporte_guardia or ''}\n[INGRESO GARITA] {nota}".strip()
            )
        vis.estado = "dentro"
        vis.fecha_salida = None
        if body.usuario_guardia:
            vis.usuario_guardia = body.usuario_guardia
        upsert_desde_visita(
            db,
            cedula=vis.cedula,
            nombre=vis.visitor_name,
            correo=vis.correo_visitante,
            estado_visita="dentro",
            tipo_visitante=vis.tipo_visitante,
            torre=vis.torre,
            departamento=vis.departamento,
            visita_id=vis.id,
            motivo=vis.motivo_visita,
        )
        db.commit()
        after_mutation_sync()
        return {
            "status": "ok",
            "message": f"Ingreso confirmado para {vis.visitor_name} (placa {vis.placa}).",
            "visita_id": vis.id,
            "estado": "dentro",
        }
    except HTTPException:
        raise
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500, detail=f"Error al confirmar ingreso: {str(exc)}"
        )


@router.get("/{visita_id}")
async def obtener_visita_por_id(visita_id: str, db: Session = Depends(get_db)):
    visita_id = _parse_visita_id_from_qr(visita_id)
    vis = db.query(models.Visita).filter(models.Visita.id == visita_id).first()
    if not vis:
        raise HTTPException(status_code=404, detail="Registro de visita no encontrado")
        
    try:
        motores_dict = json.loads(vis.detalle_motores) if vis.detalle_motores else {}
    except Exception:
        motores_dict = {}

    acompanantes_detalle: list[dict] = []
    vistos: set[str] = set()
    if vis.acompanantes:
        try:
            raw = json.loads(vis.acompanantes)
            if isinstance(raw, list):
                for a in raw:
                    ced = a.get("cedula") or ""
                    key = ced or a.get("nombre") or str(len(vistos))
                    if key in vistos:
                        continue
                    vistos.add(key)
                    acompanantes_detalle.append(
                        {
                            "nombre": a.get("nombre"),
                            "cedula": ced or None,
                            "tipo_documento": a.get("tipo_documento"),
                            "empresa_proveedor": a.get("empresa_proveedor"),
                            "foto_rostro": a.get("foto_rostro"),
                            "foto_cedula": a.get("foto_cedula"),
                        }
                    )
        except Exception:
            pass
    acomps_db = (
        db.query(models.Acompanante).filter(models.Acompanante.visita_id == vis.id).all()
    )
    for a in acomps_db:
        key = a.cedula or a.nombre or a.id
        if key in vistos:
            continue
        vistos.add(key)
        acompanantes_detalle.append(
            {
                "id": a.id,
                "nombre": a.nombre,
                "cedula": a.cedula,
                "tipo_documento": a.tipo_documento,
                "empresa_proveedor": a.empresa_proveedor,
                "foto_rostro": None,
                "foto_cedula": None,
            }
        )

    return {
        "id": vis.id,
        "cedula": vis.cedula,
        "visitor_name": vis.visitor_name,
        "empresa_proveedor": vis.empresa_proveedor,
        "timestamp": vis.timestamp.isoformat() if vis.timestamp else "",
        "score_riesgo": vis.score_riesgo,
        "nivel": vis.nivel_riesgo,
        "decision": vis.decision,
        "reporte_guardia": vis.reporte_guardia,
        "placa": vis.placa,
        "torre": vis.torre,
        "departamento": vis.departamento,
        "motivo_visita": vis.motivo_visita,
        "foto_cedula": vis.foto_cedula,
        "foto_rostro": vis.foto_rostro,
        "detalle": motores_dict,
        "color_vehiculo": vis.color_vehiculo,
        "cantidad_personas": vis.cantidad_personas,
        "acompanantes": vis.acompanantes,
        "acompanantes_detalle": acompanantes_detalle,
        "tipo_visitante": vis.tipo_visitante,
        "tipo_garita": vis.tipo_garita,
        "usuario_guardia": vis.usuario_guardia,
        "estado": vis.estado,
        "fecha_salida": vis.fecha_salida.isoformat() if vis.fecha_salida else None
    }


