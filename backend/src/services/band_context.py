"""Contexto agregado desde BD en línea (Supabase primero) para el agente BAND."""

from __future__ import annotations

import os
from datetime import datetime, timedelta
from typing import Any

import models
from database import SessionLocal, SessionRemote, remote_engine
from services import db_sync


def agent_meta() -> dict[str, str]:
    return {
        "agent_uuid": os.getenv("BAND_AGENT_UUID", "").strip(),
        "agent_handle": os.getenv("BAND_AGENT_HANDLE", "").strip(),
    }


def _session_online_first():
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


def build_operational_context(*, visit_limit: int = 25, alert_limit: int = 15) -> dict[str, Any]:
    try:
        from database import migrate_db

        migrate_db()
    except Exception:
        pass

    try:
        db, source = _session_online_first()
    except Exception as exc:
        return _context_db_unavailable(str(exc))

    try:
        now = datetime.utcnow()
        week_ago = now - timedelta(days=7)

        total_visitas = db.query(models.Visita).count()
        visitas_semana = (
            db.query(models.Visita).filter(models.Visita.timestamp >= week_ago).count()
        )
        dentro = (
            db.query(models.Visita)
            .filter(models.Visita.estado.in_(["dentro", "esperado"]))
            .count()
        )
        alto = db.query(models.Visita).filter(models.Visita.nivel_riesgo.ilike("%alto%")).count()
        medio = db.query(models.Visita).filter(models.Visita.nivel_riesgo.ilike("%medio%")).count()

        total_alertas = db.query(models.SecurityAlert).count()
        alertas_pendientes = (
            db.query(models.SecurityAlert)
            .filter(models.SecurityAlert.procesado_poll.is_(False))
            .count()
        )

        visitas_recientes = (
            db.query(models.Visita)
            .order_by(models.Visita.timestamp.desc())
            .limit(visit_limit)
            .all()
        )
        alertas_recientes = (
            db.query(models.SecurityAlert)
            .order_by(models.SecurityAlert.created_at.desc())
            .limit(alert_limit)
            .all()
        )

        def _visita_row(v: models.Visita) -> dict[str, Any]:
            return {
                "id": v.id,
                "visitante": v.visitor_name,
                "empresa": v.empresa_proveedor,
                "cedula": v.cedula,
                "placa": v.placa,
                "nivel_riesgo": v.nivel_riesgo,
                "score_riesgo": v.score_riesgo,
                "estado": getattr(v, "estado", None),
                "tipo": v.tipo_visitante,
                "timestamp": v.timestamp.isoformat() if v.timestamp else None,
                "motivo": (v.motivo_visita or "")[:200],
            }

        def _alerta_row(a: models.SecurityAlert) -> dict[str, Any]:
            return {
                "id": a.id,
                "visitante": a.visitante,
                "empresa": a.empresa,
                "nivel_riesgo": a.nivel_riesgo,
                "score_riesgo": a.score_riesgo,
                "justificacion": (a.justificacion or "")[:400],
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }

        return {
            **agent_meta(),
            "source": source,
            "sync": db_sync.sync_status(),
            "resumen_numerico": {
                "total_visitas": total_visitas,
                "visitas_ultimos_7_dias": visitas_semana,
                "personas_dentro_o_esperadas": dentro,
                "visitas_riesgo_alto": alto,
                "visitas_riesgo_medio": medio,
                "total_alertas_seguridad": total_alertas,
                "alertas_pendientes_triggerware": alertas_pendientes,
            },
            "visitas_recientes": [_visita_row(v) for v in visitas_recientes],
            "alertas_recientes": [_alerta_row(a) for a in alertas_recientes],
            "nota_evaluadores": (
                "VigilOS: captura local en garita, réplica Supabase, "
                "alertas críticas vía TriggerWare/Jira."
            ),
        }
    except Exception as exc:
        return _context_db_unavailable(str(exc))
    finally:
        db.close()


def _context_db_unavailable(err: str) -> dict[str, Any]:
    low = err.lower()
    hint = (
        "No se pudo conectar a Supabase desde Cloud Run. "
        "En GCP configure DATABASE_URL con el pooler "
        "(aws-1-us-west-2.pooler.supabase.com), no db.*.supabase.co directo."
    )
    if "connection refused" in low or "could not connect" in low:
        hint = (
            "Supabase rechazó la conexión directa (db.*.supabase.co). "
            "Use el pooler Session en variables de entorno del servicio Cloud Run."
        )
    return {
        **agent_meta(),
        "source": "unavailable",
        "sync": db_sync.sync_status(),
        "resumen_numerico": {
            "total_visitas": 0,
            "visitas_ultimos_7_dias": 0,
            "personas_dentro_o_esperadas": 0,
            "visitas_riesgo_alto": 0,
            "visitas_riesgo_medio": 0,
            "total_alertas_seguridad": 0,
            "alertas_pendientes_triggerware": 0,
        },
        "visitas_recientes": [],
        "alertas_recientes": [],
        "aviso_datos": hint,
        "error_bd": err[:300],
    }
