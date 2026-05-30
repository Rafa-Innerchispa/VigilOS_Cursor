"""Lecturas BAND: prioriza Supabase (en línea), fallback SQLite local."""

from __future__ import annotations

import json
import os
from typing import Any

from sqlalchemy.orm import Session

import models
from database import SessionLocal, SessionRemote, remote_engine
from services import db_sync
from services.band_context import agent_meta, build_operational_context
from services.band_gemini import answer_with_gemini, gemini_configured_for_band


def _session_online_first() -> tuple[Session, str]:
    db_url = os.getenv("DATABASE_URL", "")
    if db_url.startswith("postgresql"):
        return SessionLocal(), "cloud"
    if remote_engine and SessionRemote:
        db = SessionRemote()
        try:
            db.query(models.Visita).limit(1).all()
            return db, "cloud"
        except Exception:
            db.close()
    return SessionLocal(), "local"


def list_alerts_for_band(*, limit: int = 50) -> dict[str, Any]:
    db, source = _session_online_first()
    try:
        rows = (
            db.query(models.SecurityAlert)
            .order_by(models.SecurityAlert.created_at.desc())
            .limit(max(1, min(limit, 200)))
            .all()
        )
        sync = db_sync.sync_status()
        alerts = []
        for r in rows:
            jira_estado = "pendiente_triggerware"
            if r.visita_id:
                vis = db.query(models.Visita).filter(models.Visita.id == r.visita_id).first()
                if vis and vis.detalle_motores:
                    try:
                        det = json.loads(vis.detalle_motores)
                        if det.get("jira_issue_key") or det.get("salida_vehicular"):
                            jira_estado = "registrado_en_detalle"
                    except Exception:
                        pass
            alerts.append(
                {
                    "id": r.id,
                    "visita_id": r.visita_id,
                    "visitante": r.visitante,
                    "empresa": r.empresa,
                    "cedula": r.cedula,
                    "placa": r.placa,
                    "score_riesgo": r.score_riesgo,
                    "nivel_riesgo": r.nivel_riesgo,
                    "justificacion": r.justificacion,
                    "procesado_poll": r.procesado_poll,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                    "jira_sync": {
                        "estado": jira_estado,
                        "nota": (
                            "Ticket Jira vía workflow TriggerWare (conector jira_issues), "
                            "no desde este endpoint."
                        ),
                    },
                }
            )
        return {
            **agent_meta(),
            "source": source,
            "sync": sync,
            "count": len(alerts),
            "alerts": alerts,
        }
    finally:
        db.close()


async def query_for_judges(question: str, *, limit: int = 15) -> dict[str, Any]:
    """Consulta con contexto en línea + respuesta Gemini (o búsqueda si no hay IA)."""
    base = await query_risk_history_async(question, limit=limit)
    ctx = build_operational_context()
    base["resumen_operativo"] = ctx.get("resumen_numerico")
    base["gemini_configurado"] = gemini_configured_for_band()

    if gemini_configured_for_band():
        texto, motor = await answer_with_gemini(question, ctx)
        if texto:
            base["respuesta"] = texto
            base["respuesta_tipo"] = "gemini_analisis"
            base["motor_ia"] = motor
            base["ejemplos_consulta"] = _ejemplos_consulta()
            return base
        base["respuesta_tipo"] = "busqueda_bd"
        base["motor_ia"] = "none"
        base["aviso_ia"] = "Gemini/AIML no respondió; se muestra búsqueda en base de datos."
    else:
        base["respuesta_tipo"] = "busqueda_bd"
        base["aviso_ia"] = "Configure GEMINI_API_KEY en .env (ver docs/COMO_OBTENER_GEMINI_API.md)."

    base["ejemplos_consulta"] = _ejemplos_consulta()
    return base


def executive_summary_for_judges() -> dict[str, Any]:
    """Panel ejecutivo para evaluadores (sin llamar a Gemini)."""
    try:
        ctx = build_operational_context()
    except Exception as exc:
        ctx = {
            "source": "unavailable",
            "resumen_numerico": {},
            "visitas_recientes": [],
            "alertas_recientes": [],
            "aviso_datos": f"Error al leer Supabase: {exc}",
            "sync": db_sync.sync_status(),
        }
    n = ctx.get("resumen_numerico") or {}
    aviso = ctx.get("aviso_datos")
    if not aviso and (n.get("total_visitas") or 0) == 0:
        aviso = (
            "Sin visitas en Supabase aún. Deje iniciar_vigilos_cursor.bat encendido: "
            "el sync automático sube SQLite cada ~60 s (o al registrar una visita). "
            "Revise last_sync en /health."
        )
    return {
        **agent_meta(),
        "titulo": "VigilOS — Resumen para evaluadores",
        "source": ctx.get("source"),
        "sync": ctx.get("sync"),
        "gemini_configurado": gemini_configured_for_band(),
        "metricas": n,
        "ultimas_visitas": (ctx.get("visitas_recientes") or [])[:8],
        "ultimas_alertas": (ctx.get("alertas_recientes") or [])[:5],
        "aviso_datos": aviso,
        "panel_web": "/agent/v1/portal",
        "endpoints": {
            "resumen": "GET /agent/v1/summary",
            "preguntar": "POST /agent/v1/query",
            "alertas": "GET /agent/v1/alerts",
        },
        "preguntas_demo": _ejemplos_consulta(),
    }


def _ejemplos_consulta() -> list[str]:
    return [
        "¿Cuántas visitas de riesgo alto hay registradas?",
        "Resume las alertas de seguridad de la última semana",
        "¿Quién está dentro del edificio ahora?",
        "¿Hay alertas pendientes de sincronizar con TriggerWare?",
    ]


async def query_risk_history_async(question: str, *, limit: int = 15) -> dict[str, Any]:
    return query_risk_history(question, limit=limit)


def query_risk_history(question: str, *, limit: int = 15) -> dict[str, Any]:
    q = (question or "").strip().lower()
    if len(q) < 3:
        return {
            **agent_meta(),
            "error": "La pregunta debe tener al menos 3 caracteres",
            "respuesta": None,
        }

    db, source = _session_online_first()
    try:
        tokens = [t for t in q.replace("?", " ").split() if len(t) >= 3]
        visitas = (
            db.query(models.Visita)
            .order_by(models.Visita.timestamp.desc())
            .limit(200)
            .all()
        )
        hits: list[dict[str, Any]] = []
        for v in visitas:
            blob = " ".join(
                filter(
                    None,
                    [
                        v.visitor_name,
                        v.empresa_proveedor,
                        v.cedula,
                        v.placa,
                        v.motivo_visita,
                        v.reporte_guardia,
                        v.nivel_riesgo,
                        str(v.score_riesgo),
                    ],
                )
            ).lower()
            if not tokens or any(t in blob for t in tokens):
                hits.append(
                    {
                        "visita_id": v.id,
                        "visitante": v.visitor_name,
                        "empresa": v.empresa_proveedor,
                        "nivel_riesgo": v.nivel_riesgo,
                        "score_riesgo": v.score_riesgo,
                        "estado": v.estado,
                        "timestamp": v.timestamp.isoformat() if v.timestamp else None,
                    }
                )
            if len(hits) >= limit:
                break

        alertas = (
            db.query(models.SecurityAlert)
            .order_by(models.SecurityAlert.created_at.desc())
            .limit(30)
            .all()
        )
        alert_hits = []
        for a in alertas:
            blob = f"{a.visitante} {a.empresa} {a.justificacion or ''}".lower()
            if not tokens or any(t in blob for t in tokens):
                alert_hits.append(
                    {
                        "alerta_id": a.id,
                        "visitante": a.visitante,
                        "nivel_riesgo": a.nivel_riesgo,
                        "justificacion": (a.justificacion or "")[:500],
                    }
                )

        resumen = (
            f"Se encontraron {len(hits)} visita(s) y {len(alert_hits)} alerta(s) "
            f"relacionadas con «{question}» (fuente: {source})."
        )
        if not hits and not alert_hits:
            resumen = f"No hay coincidencias claras para «{question}» en el historial ({source})."

        return {
            **agent_meta(),
            "source": source,
            "pregunta": question,
            "respuesta": resumen,
            "visitas": hits[:limit],
            "alertas": alert_hits[:10],
            "sync": db_sync.sync_status(),
        }
    finally:
        db.close()
