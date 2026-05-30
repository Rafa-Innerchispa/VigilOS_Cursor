"""Sesión de evaluadores BAND (cookie firmada, sin exponer API key en el navegador)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from typing import Any

from fastapi import Request

COOKIE_NAME = "vigilos_band_session"
_SESSION_TTL_SEC = int(os.getenv("BAND_SESSION_HOURS", "12")) * 3600


def _session_secret() -> str:
    return (
        os.getenv("BAND_SESSION_SECRET", "").strip()
        or os.getenv("BAND_API_KEY", "").strip()
        or "vigilos-band-dev-only-change-me"
    )


def hash_password(password: str) -> str:
    salt = "vigilos_secret_salt_2026"
    return hashlib.sha256((password + salt).encode()).hexdigest()


def judge_roles_allowed() -> set[str]:
    raw = os.getenv("BAND_JUDGE_ROLES", "admin,juez,evaluador").strip()
    return {r.strip().lower() for r in raw.split(",") if r.strip()}


def role_may_view_band(rol: str | None) -> bool:
    if not rol:
        return False
    return rol.strip().lower() in judge_roles_allowed()


def create_session_token(*, user_id: str, email: str, nombre: str, rol: str) -> str:
    payload = {
        "uid": user_id,
        "email": email,
        "nombre": nombre,
        "rol": rol,
        "exp": int(time.time()) + _SESSION_TTL_SEC,
    }
    body = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    sig = hmac.new(
        _session_secret().encode(),
        body.encode(),
        hashlib.sha256,
    ).hexdigest()
    return f"{body}.{sig}"


def parse_session_token(token: str | None) -> dict[str, Any] | None:
    if not token or "." not in token:
        return None
    body, sig = token.rsplit(".", 1)
    expected = hmac.new(
        _session_secret().encode(),
        body.encode(),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(expected, sig):
        return None
    pad = "=" * (-len(body) % 4)
    try:
        payload = json.loads(base64.urlsafe_b64decode(body + pad))
    except (json.JSONDecodeError, ValueError):
        return None
    if payload.get("exp", 0) < time.time():
        return None
    return payload


def session_from_request(request: Request) -> dict[str, Any] | None:
    return parse_session_token(request.cookies.get(COOKIE_NAME))
