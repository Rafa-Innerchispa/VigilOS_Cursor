"""Réplica bidireccional SQLite (local) <-> PostgreSQL (Supabase Cursor)."""

from __future__ import annotations

import logging
import os
import threading
from datetime import datetime
from typing import Any, Type

from sqlalchemy.orm import Session

import models

logger = logging.getLogger(__name__)

_sync_lock = threading.Lock()
_debounce_timer: threading.Timer | None = None
_periodic_started = False
_last_sync: datetime | None = None
_last_error: str | None = None
_last_stats: dict[str, Any] | None = None


def auto_sync_enabled() -> bool:
    return os.getenv("VIGILOS_AUTO_SYNC", "true").strip().lower() in (
        "1",
        "true",
        "yes",
    )


def _debounce_seconds() -> float:
    try:
        return max(1.0, float(os.getenv("VIGILOS_SYNC_DEBOUNCE_SEC", "3")))
    except ValueError:
        return 3.0


def _interval_seconds() -> int:
    try:
        return max(30, int(os.getenv("VIGILOS_AUTO_SYNC_INTERVAL_SEC", "60")))
    except ValueError:
        return 60


def _startup_delay_seconds() -> float:
    try:
        return max(5.0, float(os.getenv("VIGILOS_SYNC_STARTUP_DELAY_SEC", "25")))
    except ValueError:
        return 25.0

# Padres primero; hijos después (FK visita_id en acompanantes / security_alerts)
SYNC_PARENT_MODELS: list[Type[Any]] = [
    models.Visita,
    models.Usuario,
    models.Persona,
]
SYNC_CHILD_MODELS: list[Type[Any]] = [
    models.Acompanante,
    models.SecurityAlert,
]
SYNC_MODELS: list[Type[Any]] = SYNC_PARENT_MODELS + SYNC_CHILD_MODELS

_CHILD_VISITA_FK: dict[Type[Any], str] = {
    models.Acompanante: "visita_id",
    models.SecurityAlert: "visita_id",
}


def _row_ts(row: Any) -> datetime:
    ts = getattr(row, "timestamp", None)
    if isinstance(ts, datetime):
        return ts
    fs = getattr(row, "fecha_salida", None)
    if isinstance(fs, datetime):
        return fs
    return datetime.min


def _to_dict(instance: Any) -> dict[str, Any]:
    return {
        col.name: getattr(instance, col.name)
        for col in instance.__table__.columns
    }


def _upsert(session: Session, model: Type[Any], data: dict[str, Any]) -> None:
    pk = data.get("id")
    if not pk:
        return
    existing = session.query(model).filter(model.id == pk).first()
    if existing:
        if _row_ts(existing) >= _row_ts_type(data):
            return
        for key, value in data.items():
            setattr(existing, key, value)
    else:
        session.add(model(**data))


def _row_ts_type(data: dict[str, Any]) -> datetime:
    ts = data.get("timestamp")
    if isinstance(ts, datetime):
        return ts
    fs = data.get("fecha_salida")
    if isinstance(fs, datetime):
        return fs
    return datetime.min


def _visita_ids(session: Session) -> set[str]:
    return {row[0] for row in session.query(models.Visita.id).all()}


def _active_estado(estado: Any) -> bool:
    return str(estado or "").lower() in ("dentro", "esperado")


def _prefer_local_visita_over_remote(loc: Any, rem: Any) -> bool:
    """No bajar de la nube un 'salido' si en garita sigue 'dentro' (fuente de verdad local)."""
    loc_est = getattr(loc, "estado", None)
    rem_est = getattr(rem, "estado", None)
    if _active_estado(loc_est) and not _active_estado(rem_est):
        return True
    return False


def _fk_visita_ok(data: dict[str, Any], valid_visita_ids: set[str]) -> bool:
    vid = data.get("visita_id")
    if not vid:
        return True
    return str(vid) in valid_visita_ids


def _merge_table(
    local: Session,
    remote: Session,
    model: Type[Any],
    *,
    valid_visita_ids: set[str] | None = None,
) -> dict[str, int]:
    pushed = pulled = merged = skipped = 0
    fk_col = _CHILD_VISITA_FK.get(model)
    local_rows = {r.id: r for r in local.query(model).all()}
    remote_rows = {r.id: r for r in remote.query(model).all()}
    all_ids = set(local_rows) | set(remote_rows)

    for row_id in all_ids:
        loc = local_rows.get(row_id)
        rem = remote_rows.get(row_id)
        if loc and rem:
            loc_data = _to_dict(loc)
            rem_data = _to_dict(rem)
            if model is models.Visita and _prefer_local_visita_over_remote(loc, rem):
                _upsert(remote, model, loc_data)
                merged += 1
                continue
            if valid_visita_ids is not None and fk_col:
                if _row_ts(loc) >= _row_ts(rem):
                    if not _fk_visita_ok(loc_data, valid_visita_ids):
                        skipped += 1
                        continue
                    _upsert(remote, model, loc_data)
                else:
                    if not _fk_visita_ok(rem_data, valid_visita_ids):
                        skipped += 1
                        continue
                    _upsert(local, model, rem_data)
            elif _row_ts(loc) >= _row_ts(rem):
                _upsert(remote, model, loc_data)
            else:
                _upsert(local, model, rem_data)
            merged += 1
        elif loc:
            loc_data = _to_dict(loc)
            if valid_visita_ids is not None and fk_col and not _fk_visita_ok(
                loc_data, valid_visita_ids
            ):
                skipped += 1
                continue
            _upsert(remote, model, loc_data)
            pushed += 1
        elif rem:
            rem_data = _to_dict(rem)
            if valid_visita_ids is not None and fk_col and not _fk_visita_ok(
                rem_data, valid_visita_ids
            ):
                skipped += 1
                continue
            _upsert(local, model, rem_data)
            pulled += 1

    out = {"pushed": pushed, "pulled": pulled, "merged": merged}
    if skipped:
        out["skipped_orphans"] = skipped
    return out


def push_usuarios_to_remote() -> dict[str, Any]:
    """Replica solo usuarios (login portal / jueces) sin esperar sync completo."""
    from database import SessionLocal, SessionRemote, remote_engine

    if not remote_engine or not SessionRemote:
        return {"ok": False, "error": "REMOTE_DATABASE_URL no configurada"}
    with _sync_lock:
        local_db = SessionLocal()
        remote_db = SessionRemote()
        try:
            pushed = 0
            for loc in local_db.query(models.Usuario).all():
                _upsert(remote_db, models.Usuario, _to_dict(loc))
                pushed += 1
            remote_db.commit()
            logger.info("Usuarios replicados a Supabase: %s", pushed)
            return {"ok": True, "pushed": pushed}
        except Exception as exc:
            remote_db.rollback()
            friendly = _format_sync_error(exc)
            logger.warning("push_usuarios fallo: %s", friendly)
            return {"ok": False, "error": friendly}
        finally:
            local_db.close()
            remote_db.close()


def run_sync_push_only() -> dict[str, Any]:
    """Sube datos locales a Supabase sin bajar filas (arranque garita con visitas activas)."""
    from database import SessionLocal, SessionRemote, remote_engine

    if not remote_engine or not SessionRemote:
        return {
            "ok": False,
            "error": "REMOTE_DATABASE_URL no configurada en .env",
        }

    with _sync_lock:
        local_db = SessionLocal()
        remote_db = SessionRemote()
        stats: dict[str, Any] = {"tables": {}, "ok": True, "mode": "push_only"}
        try:
            from database import Base, remote_engine as re

            Base.metadata.create_all(bind=re)
            for model in SYNC_PARENT_MODELS:
                pushed = 0
                for loc in local_db.query(model).all():
                    _upsert(remote_db, model, _to_dict(loc))
                    pushed += 1
                stats["tables"][model.__tablename__] = {"pushed": pushed}
            remote_db.flush()
            valid_visitas = _visita_ids(local_db) | _visita_ids(remote_db)
            for model in SYNC_CHILD_MODELS:
                pushed = 0
                skipped = 0
                for loc in local_db.query(model).all():
                    data = _to_dict(loc)
                    fk_col = _CHILD_VISITA_FK.get(model)
                    if fk_col and not _fk_visita_ok(data, valid_visitas):
                        skipped += 1
                        continue
                    _upsert(remote_db, model, data)
                    pushed += 1
                row = {"pushed": pushed}
                if skipped:
                    row["skipped_orphans"] = skipped
                stats["tables"][model.__tablename__] = row
            remote_db.commit()
            _last_sync = datetime.utcnow()
            _last_error = None
            _last_stats = stats
            logger.info("Sync push-only completado: %s", stats)
        except Exception as exc:
            remote_db.rollback()
            friendly = _format_sync_error(exc)
            _last_error = friendly
            stats["ok"] = False
            stats["error"] = friendly
            logger.exception("Error en sync push-only")
        finally:
            local_db.close()
            remote_db.close()
        _last_stats = stats
        return stats


def _local_has_active_visitas() -> bool:
    from database import SessionLocal

    db = SessionLocal()
    try:
        return (
            db.query(models.Visita)
            .filter(models.Visita.estado.in_(("dentro", "esperado")))
            .first()
            is not None
        )
    finally:
        db.close()


def run_sync() -> dict[str, Any]:
    global _last_sync, _last_error, _last_stats
    from database import SessionLocal, SessionRemote, remote_engine

    if not remote_engine or not SessionRemote:
        return {
            "ok": False,
            "error": "REMOTE_DATABASE_URL no configurada en .env",
        }

    with _sync_lock:
        local_db = SessionLocal()
        remote_db = SessionRemote()
        stats: dict[str, Any] = {"tables": {}, "ok": True}
        try:
            import models as _models  # noqa: F401
            from database import Base, remote_engine as re

            Base.metadata.create_all(bind=re)

            for model in SYNC_PARENT_MODELS:
                stats["tables"][model.__tablename__] = _merge_table(
                    local_db, remote_db, model
                )
            remote_db.flush()
            local_db.flush()
            valid_visitas = _visita_ids(local_db) | _visita_ids(remote_db)

            for model in SYNC_CHILD_MODELS:
                stats["tables"][model.__tablename__] = _merge_table(
                    local_db,
                    remote_db,
                    model,
                    valid_visita_ids=valid_visitas,
                )
            local_db.commit()
            remote_db.commit()
            _last_sync = datetime.utcnow()
            _last_error = None
            _last_stats = stats
            logger.info("Sync Cursor completado: %s", stats)
        except Exception as exc:
            local_db.rollback()
            remote_db.rollback()
            friendly = _format_sync_error(exc)
            _last_error = friendly
            stats["ok"] = False
            stats["error"] = friendly
            logger.exception("Error en sync Cursor")
        finally:
            local_db.close()
            remote_db.close()
        _last_stats = stats
        return stats


def _run_sync_background() -> None:
    try:
        run_sync()
    except Exception:
        logger.exception("Sync en segundo plano falló")


def schedule_sync() -> None:
    """Sync automático tras cada cambio (debounce ~3 s)."""
    global _debounce_timer
    if not auto_sync_enabled() or not _remote_configured():
        return

    def _debounced() -> None:
        threading.Thread(target=_run_sync_background, daemon=True).start()

    with _sync_lock:
        if _debounce_timer is not None:
            _debounce_timer.cancel()
        _debounce_timer = threading.Timer(_debounce_seconds(), _debounced)
        _debounce_timer.daemon = True
        _debounce_timer.start()


def start_periodic_sync() -> None:
    """Sync cada N segundos mientras el backend está encendido."""
    global _periodic_started
    if _periodic_started or not auto_sync_enabled() or not _remote_configured():
        return
    _periodic_started = True

    def _loop() -> None:
        _run_sync_background()
        t = threading.Timer(_interval_seconds(), _loop)
        t.daemon = True
        t.start()

    def _push_users_early() -> None:
        threading.Thread(target=push_usuarios_to_remote, daemon=True).start()

    def _first_sync() -> None:
        if _local_has_active_visitas():
            logger.info(
                "Primer sync: push-only (SQLite con visitas activas; no bajar de nube)"
            )
            threading.Thread(target=run_sync_push_only, daemon=True).start()
        else:
            logger.info("Primer sync bidireccional a Supabase")
            _run_sync_background()
        _loop()

    logger.info(
        "Auto-sync activo: debounce=%ss intervalo=%ss arranque_retrasado=%ss",
        _debounce_seconds(),
        _interval_seconds(),
        _startup_delay_seconds(),
    )
    t_users = threading.Timer(3.0, _push_users_early)
    t_users.daemon = True
    t_users.start()
    t0 = threading.Timer(_startup_delay_seconds(), _first_sync)
    t0.daemon = True
    t0.start()


def _remote_configured() -> bool:
    from database import SessionRemote

    return SessionRemote is not None


def _format_sync_error(exc: BaseException) -> str:
    msg = str(exc).strip()
    low = msg.lower()
    if "could not translate host name" in low or "name or service not known" in low:
        return (
            "No se resolvió el host de Supabase (DNS/IPv6 en Windows). "
            "Use el pooler Oregon: aws-1-us-west-2.pooler.supabase.com y usuario "
            "postgres.cbkdvwqoszqercmrjygh (ver docs/SUPABASE_VIGILOS_CURSOR.md). "
            "La garita sigue en SQLite local."
        )
    if "connection refused" in low or "timeout" in low:
        return (
            "No hay conexión al servidor Supabase. Revise firewall/VPN y el puerto 5432. "
            "Datos locales en SQLite no se pierden."
        )
    if "foreignkeyviolation" in low or "foreign key constraint" in low:
        return (
            "Sync: un acompañante o alerta referencia una visita que no existe en nube. "
            "Se omiten huérfanos; reinicie sync tras guardar visitas en garita."
        )
    if len(msg) > 280:
        return msg[:280] + "…"
    return msg


def sync_status() -> dict[str, Any]:
    from database import remote_database_info

    return {
        "remote_configured": _remote_configured(),
        "auto_sync": auto_sync_enabled(),
        "interval_sec": _interval_seconds(),
        "last_sync": _last_sync.isoformat() if _last_sync else None,
        "last_error": _last_error,
        "last_stats": _last_stats,
        "remote": remote_database_info(),
    }
