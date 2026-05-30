"""
Orquestador sobre AI/ML API: un modelo en AIML decide QUÉ modelos usar y en qué orden.
Todas las inferencias posteriores usan el mismo gateway (api.aimlapi.com/v1).

Esto cumple el criterio del hackathon: la inteligencia no va directo a Google/OpenAI,
sino que AIML API enruta cada paso según el plan generado por el orquestador.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any

from services.aiml_client import (
    MODEL_CLAUDE,
    MODEL_GEMINI,
    MODEL_GPT,
    aiml_configured,
    get_aiml_client,
)

logger = logging.getLogger(__name__)

ORCHESTRATOR_MODEL = os.getenv("AIML_MODEL_ORCHESTRATOR", MODEL_CLAUDE)

# Catálogo permitido (solo modelos vía AIML API)
CATALOGO = {
    "vision": MODEL_GEMINI,
    "investigacion": MODEL_CLAUDE,
    "decision": MODEL_GPT,
}

PLAN_DEFAULT = {
    "orquestador": ORCHESTRATOR_MODEL,
    "plan": [
        {
            "fase": "vision",
            "modelo": MODEL_GEMINI,
            "motivo": "Multimodal: rostro, cédula y placa",
        },
        {
            "fase": "investigacion",
            "modelo": MODEL_CLAUDE,
            "motivo": "Razonamiento + herramientas Bright Data",
            "usar_tools": True,
        },
        {
            "fase": "decision",
            "modelo": MODEL_GPT,
            "motivo": "Risk Card estructurada para el guardia",
        },
    ],
}


async def decidir_plan_inteligencia(
    *,
    nombre_visitante: str,
    empresa: str,
    tiene_imagenes: bool,
    tiene_placa: bool,
    motivo_visita: str | None = None,
) -> dict[str, Any]:
    """
    El orquestador (modelo en AIML API) elige el pipeline de modelos.
    Devuelve JSON con lista de fases y model IDs del catálogo AIML.
    """
    if not aiml_configured():
        return {**PLAN_DEFAULT, "fallback": "sin_aiml_key"}

    prompt = f"""Eres el orquestador de inteligencia de VigilOS (control de acceso físico).
Debes elegir qué modelos de AI/ML API usar para este visitante. Solo puedes elegir:

- vision: {MODEL_GEMINI} (imágenes: rostro, cédula, cámara)
- investigacion: {MODEL_CLAUDE} (reputación empresa, tool-use con datos públicos)
- decision: {MODEL_GPT} (risk card final human-in-the-loop)

Contexto del visitante:
- nombre: {nombre_visitante}
- empresa: {empresa or 'N/A'}
- tiene_fotos: {tiene_imagenes}
- tiene_placa_snapshot: {tiene_placa}
- motivo: {motivo_visita or 'visita'}

Devuelve SOLO JSON:
{{
  "plan": [
    {{"fase": "vision|investigacion|decision", "modelo": "id exacto del modelo", "motivo": "...", "usar_tools": false}}
  ],
  "prioridad": "seguridad|rapidez|equilibrado"
}}
Incluye siempre las 3 fases en orden lógico. Si no hay fotos, vision puede ser mínima pero debe aparecer."""

    try:
        client = get_aiml_client()
        resp = await client.chat.completions.create(
            model=ORCHESTRATOR_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "Orquestador AIML API. Solo asignas modelos del catálogo; no ejecutas tareas.",
                },
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
        )
        data = json.loads(resp.choices[0].message.content or "{}")
        plan = data.get("plan")
        if isinstance(plan, list) and len(plan) >= 1:
            return {
                "orquestador": ORCHESTRATOR_MODEL,
                "plan": plan,
                "prioridad": data.get("prioridad", "equilibrado"),
                "decidido_por": "aiml_orchestrator",
            }
    except Exception as exc:
        logger.warning("decidir_plan_inteligencia: %s", exc)

    return {**PLAN_DEFAULT, "fallback": "error_orquestador"}


def modelo_para_fase(plan: dict[str, Any], fase: str, default: str) -> str:
    for step in plan.get("plan") or []:
        if step.get("fase") == fase and step.get("modelo"):
            return str(step["modelo"])
    return CATALOGO.get(fase, default)
