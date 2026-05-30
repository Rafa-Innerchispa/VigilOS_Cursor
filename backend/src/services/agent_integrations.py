"""
Orquestación aditiva Cognee + TriggerWare (hackathon sponsors).
No sustituye SQLite/Supabase ni el pipeline AIML existente.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from services import automation_service, memory_service

logger = logging.getLogger(__name__)


async def enriquecer_contexto_con_memoria(
    *,
    empresa: str = "",
    cedula: str | None = None,
    placa: str | None = None,
) -> dict[str, Any]:
    return await memory_service.consultar_antecedentes_historicos(
        empresa=empresa,
        cedula=cedula,
        placa=placa,
    )


async def post_proceso_visita_agentes(
    *,
    visitante: str,
    empresa: str,
    risk_card: dict[str, Any],
    cedula: str | None = None,
    placa: str | None = None,
    visita_id: str | None = None,
    estado_visita: str | None = None,
) -> dict[str, Any]:
    """
    Tras guardar visita o risk card: memoria Cognee + eventos TriggerWare.
    Errores no propagan (garita sigue operando).
    """
    hallazgos = (
        risk_card.get("justificacion")
        or risk_card.get("reporte_guardia")
        or ""
    )
    from services.security_alert_service import registrar_alerta_desde_risk_card

    alerta_local = registrar_alerta_desde_risk_card(
        visitante=visitante,
        empresa=empresa,
        risk_card=risk_card,
        cedula=cedula,
        placa=placa,
        visita_id=visita_id,
    )
    memoria_task = memory_service.registrar_evento_en_memoria(
        visitante=visitante,
        empresa=empresa,
        cedula=cedula,
        placa=placa,
        hallazgos=str(hallazgos)[:1500],
        score_riesgo=risk_card.get("score_riesgo"),
        nivel=str(risk_card.get("nivel") or risk_card.get("nivel_riesgo") or ""),
        estado_visita=estado_visita,
    )
    trigger_alto = automation_service.disparar_flujo_por_alto_riesgo(
        visitante,
        empresa,
        risk_card,
        cedula=cedula,
        placa=placa,
        visita_id=visita_id,
    )
    trigger_visita = automation_service.disparar_visita_registrada(
        visitante,
        empresa,
        risk_card,
        cedula=cedula,
        placa=placa,
        visita_id=visita_id,
    )
    memoria_res, alto_res, visita_res = await asyncio.gather(
        memoria_task, trigger_alto, trigger_visita, return_exceptions=True
    )

    def _norm(x: Any) -> dict:
        if isinstance(x, Exception):
            return {"ok": False, "error": str(x)}
        return x if isinstance(x, dict) else {"raw": x}

    return {
        "security_alert": alerta_local,
        "cognee": _norm(memoria_res),
        "triggerware_alto_riesgo": _norm(alto_res),
        "triggerware_visita": _norm(visita_res),
    }


def lanzar_post_proceso_en_background(**kwargs: Any) -> None:
    """Fire-and-forget para no retrasar respuesta HTTP de garita."""
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(post_proceso_visita_agentes(**kwargs))
    except RuntimeError:
        asyncio.run(post_proceso_visita_agentes(**kwargs))
