"""Validación visual vía Gemini en AI/ML API (rostro + cédula + placa)."""

from __future__ import annotations

import json
import logging
import re

from services.aiml_client import MODEL_GEMINI, aiml_configured, get_aiml_client

logger = logging.getLogger(__name__)


def _strip_b64(data: str | None) -> str:
    if not data:
        return ""
    s = data.strip()
    if "," in s and s.startswith("data:"):
        return s.split(",", 1)[1]
    return s


def _parse_json(text: str) -> dict:
    limpio = text.strip()
    limpio = re.sub(r"^```(?:json)?\s*", "", limpio, flags=re.I)
    limpio = re.sub(r"\s*```$", "", limpio)
    return json.loads(limpio)


async def validar_identidad_visual(rostro_b64: str, cedula_b64: str) -> dict:
    if not aiml_configured():
        return {"error": "AIML_API_KEY no configurada", "es_misma_persona": None}

    rostro = _strip_b64(rostro_b64)
    cedula = _strip_b64(cedula_b64)
    if not rostro or not cedula:
        return {"error": "Faltan imágenes", "es_misma_persona": None}

    instruccion = (
        "Control de acceso. Imagen 1: rostro en vivo. Imagen 2: cédula ecuatoriana.\n"
        "Devuelve SOLO JSON:\n"
        '{"es_misma_persona":true,"confianza_match":0-100,"nombre_en_cedula":"",'
        '"numero_cedula":"","anomalias":[],"calidad_imagen":"buena|regular|mala",'
        '"alerta":""}'
    )
    try:
        client = get_aiml_client()
        resp = await client.chat.completions.create(
            model=MODEL_GEMINI,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": instruccion},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{rostro}"},
                        },
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{cedula}"},
                        },
                    ],
                }
            ],
        )
        return _parse_json(resp.choices[0].message.content or "{}")
    except Exception as exc:
        logger.warning("validar_identidad_visual: %s", exc)
        return {
            "es_misma_persona": None,
            "confianza_match": 0,
            "anomalias": [str(exc)],
            "alerta": "No se pudo validar visualmente",
        }


async def analizar_snapshot_placa(snapshot_b64: str) -> dict:
    if not aiml_configured():
        return {"placa": None, "error": "AIML_API_KEY no configurada"}

    img = _strip_b64(snapshot_b64)
    if not img:
        return {"placa": None}

    instruccion = (
        "Lee la placa del vehículo. SOLO JSON: "
        '{"placa":"","tipo_vehiculo":"","color":"","anomalias":[]}'
    )
    try:
        client = get_aiml_client()
        resp = await client.chat.completions.create(
            model=MODEL_GEMINI,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": instruccion},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{img}"},
                        },
                    ],
                }
            ],
        )
        return _parse_json(resp.choices[0].message.content or "{}")
    except Exception as exc:
        return {"placa": None, "error": str(exc)}
