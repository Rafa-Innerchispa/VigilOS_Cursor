"""Respuestas del agente BAND con Gemini (contexto desde Supabase/SQLite)."""

from __future__ import annotations

import asyncio
import json
import logging
import os
from typing import Any

logger = logging.getLogger(__name__)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
BAND_GEMINI_MODEL = os.getenv("BAND_GEMINI_MODEL", "gemini-2.0-flash").strip()


def gemini_configured_for_band() -> bool:
    if GEMINI_API_KEY:
        return True
    from services.aiml_client import aiml_configured

    return aiml_configured()


async def answer_with_gemini(question: str, context: dict[str, Any]) -> tuple[str, str]:
    """
    Devuelve (texto_respuesta, motor_usado).
    motor: gemini_direct | aiml_gateway | none
    """
    payload = json.dumps(context, ensure_ascii=False, default=str)[:12000]
    prompt = f"""Eres el agente de seguridad VigilOS para evaluadores del hackathon.
Responde en español, profesional y conciso (máximo 12 líneas).
Usa SOLO los datos JSON siguientes; no inventes visitantes ni alertas.
Si faltan datos, dilo y sugiere registrar una visita de prueba en garita.

Pregunta del evaluador: {question}

Datos del sistema (fuente: {context.get("source", "?")}):
{payload}
"""

    if GEMINI_API_KEY:
        try:
            import google.generativeai as genai

            genai.configure(api_key=GEMINI_API_KEY)
            model = genai.GenerativeModel(BAND_GEMINI_MODEL)
            response = await asyncio.to_thread(model.generate_content, prompt)
            text = (response.text or "").strip()
            if text:
                return text, "gemini_direct"
        except Exception as exc:
            logger.warning("BAND Gemini directo falló: %s", exc)

    from services.aiml_client import aiml_configured, get_aiml_client

    if aiml_configured():
        try:
            from services.aiml_client import MODEL_GEMINI

            client = get_aiml_client()
            resp = await client.chat.completions.create(
                model=MODEL_GEMINI,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Agente VigilOS. Responde en español solo con los datos JSON dados."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                max_tokens=800,
                temperature=0.2,
            )
            text = (resp.choices[0].message.content or "").strip()
            if text:
                return text, "aiml_gateway"
        except Exception as exc:
            logger.warning("BAND AIML gateway falló: %s", exc)

    return "", "none"
