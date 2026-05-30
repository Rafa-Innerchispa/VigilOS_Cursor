"""Registro único de personas (cédula) y eventos derivados de visitas."""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

import models


def _ahora() -> datetime:
    return datetime.utcnow()


def _append_evento(persona: models.Persona, evento: dict[str, Any]) -> None:
    try:
        hist = json.loads(persona.historial_eventos or "[]")
    except Exception:
        hist = []
    hist.append(evento)
    persona.historial_eventos = json.dumps(hist[-200:])
    persona.updated_at = _ahora()


def upsert_desde_visita(
    db: Session,
    *,
    cedula: str | None,
    nombre: str | None,
    correo: str | None = None,
    estado_visita: str | None = None,
    tipo_visitante: str | None = None,
    torre: str | None = None,
    departamento: str | None = None,
    visita_id: str | None = None,
    motivo: str | None = None,
) -> models.Persona | None:
    ced = (cedula or "").strip()
    if len(ced) < 5:
        return None

    persona = (
        db.query(models.Persona).filter(models.Persona.cedula == ced).first()
    )
    if not persona:
        persona = models.Persona(
            id=str(uuid.uuid4()),
            cedula=ced,
            nombre_completo=(nombre or "").strip() or None,
            correo=(correo or "").strip() or None,
            ultimo_estado=estado_visita,
            historial_eventos="[]",
            created_at=_ahora(),
            updated_at=_ahora(),
        )
        db.add(persona)
    else:
        if nombre and nombre.strip():
            persona.nombre_completo = nombre.strip()
        if correo and correo.strip():
            persona.correo = correo.strip()
        if estado_visita:
            persona.ultimo_estado = estado_visita
        persona.updated_at = _ahora()

    _append_evento(
        persona,
        {
            "ts": _ahora().isoformat(),
            "visita_id": visita_id,
            "estado": estado_visita,
            "tipo": tipo_visitante or "Visitante",
            "torre": torre,
            "departamento": departamento,
            "motivo": motivo,
        },
    )
    return persona


def _visita_timeline_row(v: models.Visita, *, rol: str = "titular") -> dict[str, Any]:
    return {
        "id": v.id,
        "visitor_name": v.visitor_name,
        "estado": v.estado,
        "torre": v.torre,
        "departamento": v.departamento,
        "motivo_visita": v.motivo_visita,
        "tipo_visitante": v.tipo_visitante,
        "tipo_garita": v.tipo_garita,
        "timestamp": v.timestamp.isoformat() if v.timestamp else None,
        "fecha_salida": v.fecha_salida.isoformat() if v.fecha_salida else None,
        "placa": v.placa,
        "rol_en_visita": rol,
    }


def timeline_persona(db: Session, cedula: str, limit: int = 200) -> dict[str, Any]:
    """Todas las visitas (dentro, salido, esperado, etc.) + ingresos como acompañante."""
    ced = cedula.strip()
    persona = (
        db.query(models.Persona).filter(models.Persona.cedula == ced).first()
    )
    visitas_titular = (
        db.query(models.Visita)
        .filter(models.Visita.cedula == ced)
        .order_by(models.Visita.timestamp.desc())
        .limit(limit)
        .all()
    )
    ids_vistos: set[str] = set()
    filas: list[dict[str, Any]] = []
    for v in visitas_titular:
        ids_vistos.add(v.id)
        filas.append(_visita_timeline_row(v, rol="titular"))

    acomp_rows = (
        db.query(models.Acompanante)
        .filter(models.Acompanante.cedula == ced)
        .order_by(models.Acompanante.timestamp.desc())
        .limit(limit)
        .all()
    )
    for a in acomp_rows:
        v = db.query(models.Visita).filter(models.Visita.id == a.visita_id).first()
        if not v or v.id in ids_vistos:
            continue
        ids_vistos.add(v.id)
        row = _visita_timeline_row(v, rol="acompanante")
        row["visitor_name"] = a.nombre or v.visitor_name
        row["nota"] = f"Acompañante de {v.visitor_name or 'titular'}"
        filas.append(row)

    filas.sort(
        key=lambda x: x.get("timestamp") or "",
        reverse=True,
    )

    eventos = []
    if persona:
        try:
            eventos = json.loads(persona.historial_eventos or "[]")
        except Exception:
            eventos = []

    dentro = sum(1 for f in filas if f.get("estado") == "dentro")
    salido = sum(1 for f in filas if f.get("estado") == "salido")

    return {
        "persona": {
            "id": persona.id if persona else None,
            "cedula": ced,
            "nombre_completo": persona.nombre_completo if persona else None,
            "correo": persona.correo if persona else None,
            "ultimo_estado": persona.ultimo_estado if persona else None,
        }
        if persona
        else {"cedula": ced, "nombre_completo": None},
        "visitas": filas[:limit],
        "resumen": {
            "total": len(filas),
            "dentro": dentro,
            "salido": salido,
            "incluye_todos_estados": True,
        },
        "eventos": eventos,
    }
