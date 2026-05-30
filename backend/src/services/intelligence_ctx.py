"""Override por petición del gateway de inteligencia (AIML vs directo)."""
from __future__ import annotations

from contextvars import ContextVar

_intel_override: ContextVar[str | None] = ContextVar("vigil_intel_override", default=None)


def set_intel_override(mode: str | None) -> object:
    return _intel_override.set(mode)


def reset_intel_override(token: object) -> None:
    _intel_override.reset(token)  # type: ignore[arg-type]


def get_intel_override() -> str | None:
    return _intel_override.get()


def gateway_label(via_aiml: bool) -> str:
    return "aiml_api" if via_aiml else "direct"
