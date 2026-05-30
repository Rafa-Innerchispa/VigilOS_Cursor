"""
Pipeline hackathon vía AI/ML API únicamente:
  0) Orquestador AIML decide qué modelos usar (Claude/Gemini/GPT en aimlapi.com)
  1) Visión — modelo elegido (típ. Gemini)
  2) Investigación — modelo elegido (típ. Claude + Bright Data tools)
  3) Decisión — modelo elegido (típ. GPT-4o) Risk Card

Ninguna llamada directa a Google AI Studio ni api.openai.com.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from services.agente_aiml import investigar_visitante
from services.aiml_client import (
    MODEL_GPT,
    aiml_configured,
    aiml_credits_saver,
    aiml_skip_orchestrator,
    get_aiml_client,
)
from services.agent_integrations import enriquecer_contexto_con_memoria, post_proceso_visita_agentes
from services.aiml_orchestrator import PLAN_DEFAULT, decidir_plan_inteligencia, modelo_para_fase
from services.gemini_validacion import analizar_snapshot_placa, validar_identidad_visual
from services import automation_service, memory_service

logger = logging.getLogger(__name__)


async def analisis_completo_hackathon(
    *,
    nombre_visitante: str,
    empresa: str = "",
    cedula: str | None = None,
    rostro_b64: str | None = None,
    cedula_b64: str | None = None,
    snapshot_placa_b64: str | None = None,
    contexto_voz: str | None = None,
    timeout_segundos: float = 45.0,
) -> dict[str, Any]:
    if not aiml_configured():
        return {
            "ok": False,
            "error": "Configure AIML_API_KEY en .env",
            "powered_by": "AI/ML API (no configurada)",
        }

    async def _run() -> dict[str, Any]:
        if aiml_skip_orchestrator():
            plan_aiml = {**PLAN_DEFAULT, "decidido_por": "plan_fijo_ahorro_creditos"}
        else:
            plan_aiml = await decidir_plan_inteligencia(
                nombre_visitante=nombre_visitante,
                empresa=empresa or "",
                tiene_imagenes=bool(rostro_b64 and cedula_b64),
                tiene_placa=bool(snapshot_placa_b64),
            )

        tareas: dict[str, Any] = {}
        if rostro_b64 and cedula_b64:
            tareas["validacion_visual"] = validar_identidad_visual(
                rostro_b64, cedula_b64
            )
        if snapshot_placa_b64:
            tareas["placa"] = analizar_snapshot_placa(snapshot_placa_b64)

        resultados_gemini: dict[str, Any] = {}
        if tareas:
            keys = list(tareas.keys())
            vals = await asyncio.gather(*tareas.values(), return_exceptions=True)
            for k, v in zip(keys, vals):
                resultados_gemini[k] = (
                    {"error": str(v)} if isinstance(v, Exception) else v
                )

        memoria_cognee = await enriquecer_contexto_con_memoria(
            empresa=empresa or "",
            cedula=cedula,
        )

        investigacion = {"riesgo": "BAJO", "resumen_reputacion": "Sin empresa"}
        if empresa and empresa.strip() and not aiml_credits_saver():
            try:
                investigacion = await asyncio.wait_for(
                    investigar_visitante(nombre_visitante, empresa, cedula),
                    timeout=22.0,
                )
            except asyncio.TimeoutError:
                investigacion = {
                    "riesgo": "MEDIO",
                    "resumen_reputacion": "Investigación excedió tiempo límite",
                }
        elif aiml_credits_saver() and empresa and empresa.strip():
            investigacion = {
                "riesgo": "BAJO",
                "resumen_reputacion": "Modo ahorro: Claude omitido (AIML_CREDITS_SAVER=false para demo 3 modelos)",
            }

        if memoria_cognee.get("ok") and memoria_cognee.get("texto"):
            if isinstance(investigacion, dict):
                investigacion["memoria_cognee"] = memoria_cognee.get("texto")

        contexto = {
            "visitante": nombre_visitante,
            "empresa": empresa,
            "cedula": cedula,
            "memoria_cognee": memoria_cognee,
            "validacion_visual_gemini": resultados_gemini.get("validacion_visual"),
            "placa_gemini": resultados_gemini.get("placa"),
            "investigacion_claude": investigacion,
        }
        if contexto_voz and contexto_voz.strip():
            contexto["reporte_voz_guardia"] = contexto_voz.strip()

        model_decision = modelo_para_fase(plan_aiml, "decision", MODEL_GPT)
        client = get_aiml_client()
        risk_resp = await client.chat.completions.create(
            model=model_decision,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Oficial de seguridad VigilOS. Human-in-the-loop: solo recomiendas. "
                        "JSON: score_riesgo (0-100), nivel (BAJO|MEDIO|ALTO), "
                        "recomendacion (ACCESO|REVISION|DENEGADO_SUGERIDO), "
                        "justificacion (español claro), alertas_criticas (array)."
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(contexto, ensure_ascii=False),
                },
            ],
            response_format={"type": "json_object"},
        )
        risk_card = json.loads(risk_resp.choices[0].message.content or "{}")

        integraciones = await post_proceso_visita_agentes(
            visitante=nombre_visitante,
            empresa=empresa or "Invitado",
            risk_card=risk_card,
            cedula=cedula,
            estado_visita="analisis_hackathon",
        )

        return {
            "ok": True,
            "powered_by": "Ecosistema VigilOS: AIML + Cognee + TriggerWare + Bright Data",
            "plan_orquestacion": plan_aiml,
            "modelo_decision": model_decision,
            "gateway": "https://api.aimlapi.com/v1",
            "sponsors": {
                "cognee": memory_service.cognee_configured(),
                "triggerware": automation_service.triggerware_configured(),
            },
            "memoria_historica_consultada": memoria_cognee.get("texto"),
            "integraciones": integraciones,
            "validacion_visual": resultados_gemini.get("validacion_visual"),
            "lectura_placa": resultados_gemini.get("placa"),
            "investigacion_empresa": investigacion,
            "risk_card": risk_card,
            "contexto": contexto,
        }

    try:
        return await asyncio.wait_for(_run(), timeout=timeout_segundos)
    except asyncio.TimeoutError:
        return {
            "ok": False,
            "error": "Timeout del pipeline hackathon",
            "powered_by": "AI/ML API",
            "risk_card": {
                "score_riesgo": 25,
                "nivel": "MEDIO",
                "recomendacion": "REVISION",
                "justificacion": "Análisis IA incompleto por tiempo. Valide manualmente.",
                "alertas_criticas": [],
            },
        }
