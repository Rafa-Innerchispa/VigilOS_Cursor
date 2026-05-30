import json
import logging
import os
from typing import Any

from openai import AsyncOpenAI

from services.aiml_client import (
    MODEL_GPT,
    aiml_credits_saver,
    get_aiml_client,
    intelligence_via_aiml,
)

logger = logging.getLogger(__name__)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
_client: AsyncOpenAI | None = None


def _get_client() -> AsyncOpenAI | None:
    global _client
    if intelligence_via_aiml():
        try:
            return get_aiml_client()
        except RuntimeError:
            return None
    if not OPENAI_API_KEY:
        return None
    if _client is None:
        _client = AsyncOpenAI(api_key=OPENAI_API_KEY)
    return _client


def _model_reporte() -> str:
    return MODEL_GPT if intelligence_via_aiml() else "gpt-4o"


def _resumir_payload(data: Any, max_len: int = 1200) -> str:
    try:
        text = json.dumps(data, ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        text = str(data)
    return text[:max_len]


async def generar_reporte_guardia(
    score: int,
    señales_bright: dict[str, Any],
    señales_gemini: dict[str, Any],
) -> tuple[str, str]:
    client = _get_client()
    if client is None:
        return _fallback_local(score, señales_bright, señales_gemini), "fallback"

    prompt = f"""
Eres el asistente de seguridad del edificio Torres Bellini (VigilOS).
Redacta UN solo párrafo en español (3-4 oraciones máximo) para el guardia de garita.

Score de riesgo: {score}/100 (0=seguro, 100=máximo riesgo).

Señales Bright Data (identidad + web):
{_resumir_payload(señales_bright)}

Señales Gemini (visión):
{_resumir_payload(señales_gemini)}

Instrucciones:
- Lenguaje claro, sin tecnicismos.
- Indica explícitamente: PERMITIR ACCESO, REVISAR CON CUIDADO o DENEGAR ACCESO según el score.
- Menciona solo los hallazgos más relevantes (rostro, antecedentes simulados, alertas web, comportamiento visual).
- No inventes datos que no estén en las señales.
"""

    try:
        response = await client.chat.completions.create(
            model=_model_reporte(),
            messages=[{"role": "user", "content": prompt}],
            max_tokens=120 if aiml_credits_saver() else 220,
            temperature=0.4,
        )
        content = response.choices[0].message.content
        if content and content.strip():
            fuente = "aiml_api" if intelligence_via_aiml() else "openai"
            return content.strip(), fuente
    except Exception as exc:
        logger.exception("OpenAI generar_reporte_guardia: %s", exc)

    return _fallback_local(score, señales_bright, señales_gemini), "fallback"


def _fallback_local(
    score: int,
    señales_bright: dict[str, Any],
    señales_gemini: dict[str, Any],
) -> str:
    if score <= 35:
        accion = "PERMITIR ACCESO"
    elif score <= 70:
        accion = "REVISAR CON CUIDADO"
    else:
        accion = "DENEGAR ACCESO"

    alertas_web = señales_bright.get("serp_flags", {}).get("alertas_detectadas", False)
    match = señales_gemini.get("match_facial", {}).get("parsed", {})
    confianza = match.get("confianza", "N/D")

    texto = (
        f"Score de riesgo {score}/100. Recomendación: {accion}. "
        f"Confianza del match facial: {confianza}."
    )
    if alertas_web:
        texto += " Se detectaron alertas en búsqueda web del proveedor; escalar a supervisor."
    if match.get("mismo_individuo") is False:
        texto += " El rostro no coincide con la cédula."
    return texto
