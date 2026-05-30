"""
Memoria de largo plazo con Cognee (grafo de conocimiento).
Módulo aditivo: si no hay COGNEE_API_KEY, todas las funciones son no-op.
Docs: https://docs.cognee.ai/api-reference/introduction
"""

from __future__ import annotations

import logging
import os
from typing import Any

import httpx

logger = logging.getLogger(__name__)

COGNEE_API_KEY = os.getenv("COGNEE_API_KEY", "").strip()
COGNEE_BASE_URL = os.getenv("COGNEE_BASE_URL", "https://api.cognee.ai").rstrip("/")
COGNEE_DATASET = os.getenv("COGNEE_DATASET", "vigilos_security")
COGNEE_ENABLED = os.getenv("COGNEE_ENABLED", "true").lower() in ("1", "true", "yes")


def cognee_configured() -> bool:
    return COGNEE_ENABLED and bool(COGNEE_API_KEY)


def _headers() -> dict[str, str]:
    return {
        "Authorization": f"Bearer {COGNEE_API_KEY}",
        "X-Api-Key": COGNEE_API_KEY,
    }


async def registrar_evento_en_memoria(
    *,
    visitante: str,
    empresa: str,
    cedula: str | None = None,
    placa: str | None = None,
    hallazgos: str = "",
    score_riesgo: int | None = None,
    nivel: str | None = None,
    estado_visita: str | None = None,
) -> dict[str, Any]:
    """Ingesta un hecho de seguridad en Cognee (add + cognify en background)."""
    if not cognee_configured():
        return {"ok": False, "motivo": "cognee_no_configurado"}

    texto = (
        f"Evento VigilOS: visitante {visitante}, empresa {empresa or 'N/A'}, "
        f"cédula {cedula or 'N/A'}, placa {placa or 'N/A'}, estado {estado_visita or 'N/A'}, "
        f"riesgo {nivel or 'N/A'} (score {score_riesgo if score_riesgo is not None else 'N/A'}). "
        f"Hallazgos: {hallazgos or 'sin novedad'}."
    )

    try:
        async with httpx.AsyncClient(timeout=45.0) as client:
            add_resp = await client.post(
                f"{COGNEE_BASE_URL}/api/v1/add",
                headers=_headers(),
                data={
                    "datasetName": COGNEE_DATASET,
                    "run_in_background": "true",
                    "node_set": "security_log",
                },
                files=[("data", ("vigilos_event.txt", texto.encode("utf-8"), "text/plain"))],
            )
            if add_resp.status_code >= 400:
                logger.warning("Cognee add HTTP %s: %s", add_resp.status_code, add_resp.text[:300])
                return {"ok": False, "error": add_resp.text[:300]}

            cognify_resp = await client.post(
                f"{COGNEE_BASE_URL}/api/v1/cognify",
                headers={**_headers(), "Content-Type": "application/json"},
                json={"datasets": [COGNEE_DATASET]},
            )
            if cognify_resp.status_code >= 400:
                logger.info("Cognee cognify pendiente o en cola: %s", cognify_resp.status_code)

            logger.info("Cognee: evento indexado para %s / %s", visitante, empresa)
            return {"ok": True, "dataset": COGNEE_DATASET}
    except Exception as exc:
        logger.error("Cognee registrar_evento: %s", exc)
        return {"ok": False, "error": str(exc)}


async def consultar_antecedentes_historicos(
    *,
    empresa: str | None = None,
    cedula: str | None = None,
    placa: str | None = None,
) -> dict[str, Any]:
    """Búsqueda semántica en el grafo Cognee antes de investigar con LLM."""
    if not cognee_configured():
        return {
            "ok": False,
            "texto": "Memoria Cognee no configurada (opcional hackathon).",
            "antecedentes": [],
        }

    partes = []
    if empresa and empresa.strip():
        partes.append(f"empresa {empresa.strip()}")
    if cedula and cedula.strip():
        partes.append(f"cédula {cedula.strip()}")
    if placa and placa.strip():
        partes.append(f"placa {placa.strip()}")
    if not partes:
        return {"ok": False, "texto": "Sin criterios para memoria.", "antecedentes": []}

    query = (
        "¿Qué visitas, alertas de riesgo, incidencias o patrones repetidos existen sobre "
        + ", ".join(partes)
        + " en el edificio VigilOS?"
    )

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{COGNEE_BASE_URL}/api/v1/search",
                headers={**_headers(), "Content-Type": "application/json"},
                json={
                    "query": query,
                    "search_type": "GRAPH_COMPLETION",
                    "datasets": [COGNEE_DATASET],
                    "top_k": 5,
                },
            )
            if resp.status_code >= 400:
                return {"ok": False, "texto": f"Error Cognee search: {resp.status_code}", "antecedentes": []}

            data = resp.json()
            fragmentos: list[str] = []
            if isinstance(data, dict):
                for key in ("results", "data", "response", "content"):
                    val = data.get(key)
                    if isinstance(val, str) and val.strip():
                        fragmentos.append(val.strip())
                    elif isinstance(val, list):
                        for item in val:
                            if isinstance(item, str):
                                fragmentos.append(item)
                            elif isinstance(item, dict):
                                fragmentos.append(
                                    str(item.get("text") or item.get("content") or item)
                                )
            texto = " ".join(fragmentos).strip() or "Sin antecedentes previos en memoria Cognee."
            return {"ok": True, "texto": texto[:2000], "antecedentes": fragmentos[:5], "query": query}
    except Exception as exc:
        logger.error("Cognee search: %s", exc)
        return {"ok": False, "texto": f"Error consultando memoria: {exc}", "antecedentes": []}
