"""Endpoints demo hackathon — no reemplazan /visita/nueva."""

import os

import httpx
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from services.aiml_client import aiml_configured
from services import automation_service, bright_data, memory_service
from services.hackathon_pipeline import analisis_completo_hackathon
from services.speech_service import speechmatics_configured, transcribir_audio_control

router = APIRouter(tags=["hackathon"])

LOCAL_BRIDGE_URL = os.getenv("LOCAL_BRIDGE_URL", "http://localhost:8081").rstrip("/")


class AnalisisCompletoRequest(BaseModel):
    nombre_visitante: str = Field(..., min_length=2)
    empresa: str = ""
    cedula: str | None = None
    rostro_b64: str | None = None
    cedula_b64: str | None = None
    snapshot_placa_b64: str | None = None
    usar_snapshots_bridge: bool = False


@router.get("/hackathon/status")
async def hackathon_status():
    bridge_ok = False
    bridge_detail: dict = {}
    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            r = await client.get(f"{LOCAL_BRIDGE_URL}/health")
            bridge_ok = r.status_code == 200
            if bridge_ok:
                bridge_detail = r.json()
    except Exception as exc:
        bridge_detail = {"error": str(exc)}

    return {
        "aiml_configured": aiml_configured(),
        "speechmatics_configured": speechmatics_configured(),
        "cognee_configured": memory_service.cognee_configured(),
        "triggerware_configured": automation_service.triggerware_configured(),
        "bridge_url": LOCAL_BRIDGE_URL,
        "bridge_ok": bridge_ok,
        "bridge": bridge_detail,
        "pipeline": (
            "Cognee (memoria) -> AIML orquestador -> vision -> investigacion Bright Data -> "
            "decision -> Cognee (guardar) -> TriggerWare (eventos)"
        ),
        "gateway": "https://api.aimlapi.com/v1",
        "placa_bright_data": (
            "Solo OSINT SERP público opcional; datos vehículo = demo local (no scraping ANT oficial)"
        ),
        "bright_data_scrapers": bright_data.dataset_scrapers_enabled(),
        "nota_hackathon": "Toda inferencia LLM debe usar AIML_API_KEY, no GEMINI_API_KEY ni OPENAI_API_KEY directos",
    }


@router.get("/hardware/snapshots")
async def proxy_bridge_snapshots():
    """Frontend puede pedir cámaras vía backend (mismo origen que API)."""
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            r = await client.get(f"{LOCAL_BRIDGE_URL}/snapshots")
            if r.status_code != 200:
                raise HTTPException(status_code=502, detail=r.text)
            return r.json()
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Bridge no disponible en {LOCAL_BRIDGE_URL}: {exc}",
        )


@router.post("/hackathon/analisis-completo")
async def analisis_completo(body: AnalisisCompletoRequest):
    placa_b64 = body.snapshot_placa_b64
    if body.usar_snapshots_bridge and not placa_b64:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                r = await client.get(f"{LOCAL_BRIDGE_URL}/snapshots")
                if r.status_code == 200:
                    data = r.json()
                    placa_b64 = (data.get("lpr") or {}).get("base64")
        except Exception:
            pass

    result = await analisis_completo_hackathon(
        nombre_visitante=body.nombre_visitante,
        empresa=body.empresa or "Invitado",
        cedula=body.cedula,
        rostro_b64=body.rostro_b64,
        cedula_b64=body.cedula_b64,
        snapshot_placa_b64=placa_b64,
    )
    if not result.get("ok") and result.get("error"):
        raise HTTPException(status_code=503, detail=result["error"])
    return result


@router.post("/hackathon/agente-voz-y-datos")
async def ejecutar_agente_con_voz(
    nombre_visitante: str = Form(...),
    empresa: str = Form(""),
    cedula: str | None = Form(None),
    rostro_b64: str | None = Form(None),
    cedula_b64: str | None = Form(None),
    audio_reporte: UploadFile | None = File(None),
):
    """
    Demo hackathon: Speechmatics transcribe audio del guardia + pipeline AIML.
    """
    comentario_guardia = ""
    if audio_reporte and audio_reporte.filename:
        audio_bytes = await audio_reporte.read()
        if audio_bytes:
            comentario_guardia = await transcribir_audio_control(
                audio_bytes,
                filename=audio_reporte.filename or "reporte.webm",
            )

    empresa_ctx = empresa or "Invitado"
    if comentario_guardia and not comentario_guardia.startswith("Error"):
        empresa_ctx = f"{empresa_ctx}. Reporte voz guardia: {comentario_guardia}"

    result = await analisis_completo_hackathon(
        nombre_visitante=nombre_visitante,
        empresa=empresa_ctx,
        cedula=cedula,
        rostro_b64=rostro_b64,
        cedula_b64=cedula_b64,
        contexto_voz=comentario_guardia if not comentario_guardia.startswith("Error") else None,
    )
    result["transcripcion_voz_guardia"] = comentario_guardia or "No se envió audio."
    if not result.get("ok") and result.get("error"):
        raise HTTPException(status_code=503, detail=result["error"])
    return result
