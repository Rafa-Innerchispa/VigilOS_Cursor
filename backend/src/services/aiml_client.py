"""Cliente unificado AI/ML API (OpenAI-compatible)."""

from __future__ import annotations

import os

from openai import AsyncOpenAI

AIML_BASE_URL = os.getenv("AIML_BASE_URL", "https://api.aimlapi.com/v1").strip()

MODEL_GEMINI = os.getenv("AIML_MODEL_GEMINI", "google/gemini-2.0-flash")
MODEL_CLAUDE = os.getenv("AIML_MODEL_CLAUDE", "anthropic/claude-sonnet-4")
MODEL_GPT = os.getenv("AIML_MODEL_GPT", "gpt-4o")


def _aiml_key() -> str:
    return os.getenv("AIML_API_KEY", "").strip()


def aiml_configured() -> bool:
    return bool(_aiml_key())


def aiml_credits_saver() -> bool:
    """Menos llamadas LLM (ahorra créditos AIML). Recomendado con saldo bajo."""
    return os.getenv("AIML_CREDITS_SAVER", "true").strip().lower() in (
        "1",
        "true",
        "yes",
    )


def aiml_skip_orchestrator() -> bool:
    return aiml_credits_saver() or os.getenv("AIML_SKIP_ORCHESTRATOR", "").lower() in (
        "1",
        "true",
        "yes",
    )


def intelligence_via_aiml() -> bool:
    """
    True = Gemini/OpenAI del flujo de garita usan AI/ML API (hackathon).
    auto (default): AIML si hay AIML_API_KEY.
    false: APIs directas (GEMINI_API_KEY / OPENAI_API_KEY).
    Header X-Vigil-Inteligencia: aiml|direct anula el .env por petición.
    """
    from services.intelligence_ctx import get_intel_override

    override = get_intel_override()
    if override == "direct":
        return False
    if override == "aiml":
        return aiml_configured()

    mode = os.getenv("INTELLIGENCE_VIA_AIML", "auto").strip().lower()
    if mode in ("0", "false", "no", "direct"):
        return False
    if mode in ("1", "true", "yes", "aiml"):
        return aiml_configured()
    return aiml_configured()


def get_aiml_client() -> AsyncOpenAI:
    key = _aiml_key()
    if not key:
        raise RuntimeError("AIML_API_KEY no configurada en .env")
    return AsyncOpenAI(base_url=AIML_BASE_URL, api_key=key)


def intelligence_status() -> dict:
    return {
        "gateway": (AIML_BASE_URL if intelligence_via_aiml() else "direct"),
        "aiml_api_key": aiml_configured(),
        "modo": os.getenv("INTELLIGENCE_VIA_AIML", "auto"),
        "ahorro_creditos": aiml_credits_saver(),
        "modelos": {
            "vision": MODEL_GEMINI,
            "texto_decision": MODEL_GPT,
            "investigacion": MODEL_CLAUDE,
        },
    }
