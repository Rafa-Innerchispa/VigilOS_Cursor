"""Acceso BAND: sesión de juez (cookie) o X-API-Key (integraciones)."""

from __future__ import annotations

import os

from fastapi import Header, HTTPException, Query, Request

from deps.band_session import session_from_request

BAND_API_KEY = os.getenv("BAND_API_KEY", "").strip()
BAND_AGENT_UUID = os.getenv("BAND_AGENT_UUID", "").strip()
BAND_AGENT_HANDLE = os.getenv("BAND_AGENT_HANDLE", "").strip()


def _allow_query_key() -> bool:
    return os.getenv("BAND_ALLOW_QUERY_KEY", "false").strip().lower() in (
        "1",
        "true",
        "yes",
    )


def _validate_band_key(provided: str | None) -> None:
    if not BAND_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="BAND_API_KEY no configurada en el servidor (.env)",
        )
    if not provided or provided.strip() != BAND_API_KEY:
        raise HTTPException(
            status_code=401,
            detail="No autorizado. Inicie sesión en /agent/v1/portal o use X-API-Key.",
        )


async def require_band_access(
    request: Request,
    x_api_key: str | None = Header(None, alias="X-API-Key"),
    api_key: str | None = Query(None, description="Solo integraciones; desactivado por defecto"),
) -> dict | None:
    """
    Retorna payload de sesión de juez si hay cookie válida; None si acceso por API key.
    """
    sess = session_from_request(request)
    if sess:
        return sess

    key = x_api_key
    if not key and _allow_query_key() and api_key:
        key = api_key
    if key:
        _validate_band_key(key)
        return None

    raise HTTPException(
        status_code=401,
        detail="Inicie sesión en el portal de evaluadores (/agent/v1/portal).",
    )


async def require_band_api_key(
    request: Request,
    x_api_key: str | None = Header(None, alias="X-API-Key"),
    api_key: str | None = Query(None),
) -> None:
    await require_band_access(request, x_api_key, api_key)
