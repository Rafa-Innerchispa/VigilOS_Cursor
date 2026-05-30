"""Alertas de seguridad en SQLite para el flujo TriggerWare (poll/deltas)."""

from __future__ import annotations

import logging
import uuid
from typing import Any

from database import SessionLocal, after_mutation_sync
from models import SecurityAlert

logger = logging.getLogger(__name__)


def es_riesgo_elevado(risk_card: dict[str, Any]) -> bool:
    nivel = str(risk_card.get("nivel") or risk_card.get("nivel_riesgo") or "").upper()
    score = int(risk_card.get("score_riesgo") or 0)
    return nivel in ("ALTO", "MEDIO") or score >= 60


def registrar_alerta_desde_risk_card(
    *,
    visitante: str,
    empresa: str,
    risk_card: dict[str, Any],
    cedula: str | None = None,
    placa: str | None = None,
    visita_id: str | None = None,
) -> dict[str, Any]:
    """Inserta fila en security_alerts si el riesgo amerita automatización."""
    if not es_riesgo_elevado(risk_card):
        return {"ok": False, "motivo": "riesgo_bajo_sin_alerta"}

    nivel = str(risk_card.get("nivel") or risk_card.get("nivel_riesgo") or "MEDIO").upper()
    score = int(risk_card.get("score_riesgo") or 0)
    justificacion = (
        risk_card.get("justificacion")
        or risk_card.get("reporte_guardia")
        or ""
    )

    db = SessionLocal()
    try:
        alert_id = str(uuid.uuid4())
        row = SecurityAlert(
            id=alert_id,
            visita_id=visita_id,
            visitante=visitante[:255],
            empresa=empresa[:255],
            cedula=cedula,
            placa=placa,
            score_riesgo=score,
            nivel_riesgo=nivel,
            justificacion=str(justificacion)[:15000] if justificacion else None,
        )
        db.add(row)
        db.commit()
        after_mutation_sync()
        logger.info(
            "security_alerts: insertada alerta %s (%s / %s)",
            alert_id,
            nivel,
            empresa,
        )
        return {
            "ok": True,
            "alerta_id": alert_id,
            "nivel_riesgo": nivel,
            "score_riesgo": score,
        }
    except Exception as exc:
        db.rollback()
        logger.exception("Error insertando security_alerts")
        return {"ok": False, "error": str(exc)}
    finally:
        db.close()


def registrar_alerta_manual(
    *,
    visitante: str,
    empresa: str,
    reporte: str,
    nivel: str = "ALTO",
    score: int | None = None,
    cedula: str | None = None,
    placa: str | None = None,
    visita_id: str | None = None,
) -> dict[str, Any]:
    risk_card = {
        "nivel": (nivel or "ALTO").upper(),
        "score_riesgo": int(score or 70),
        "justificacion": reporte,
    }
    return registrar_alerta_desde_risk_card(
        visitante=visitante,
        empresa=empresa,
        risk_card=risk_card,
        cedula=cedula,
        placa=placa,
        visita_id=visita_id,
    )


def listar_alertas_recientes(
    *,
    solo_alto_medio: bool = True,
    limit: int = 50,
) -> list[dict[str, Any]]:
    """Lectura para TriggerWare (custom connector) o diagnóstico."""
    db = SessionLocal()
    try:
        q = db.query(SecurityAlert).order_by(SecurityAlert.created_at.desc())
        if solo_alto_medio:
            q = q.filter(SecurityAlert.nivel_riesgo.in_(["ALTO", "MEDIO"]))
        rows = q.limit(max(1, min(limit, 200))).all()
        return [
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
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    finally:
        db.close()
