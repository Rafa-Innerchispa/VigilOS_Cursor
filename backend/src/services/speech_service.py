"""Transcripción de voz con Speechmatics (hackathon Speech-to-Text)."""

from __future__ import annotations

import asyncio
import json
import logging
import os

import httpx

logger = logging.getLogger(__name__)

SPEECHMATICS_URL = os.getenv(
    "SPEECHMATICS_URL", "https://asr.api.speechmatics.com/v2/jobs"
).rstrip("/")


def speechmatics_configured() -> bool:
    return bool(os.getenv("SPEECHMATICS_API_KEY", "").strip())


def _headers() -> dict[str, str]:
    key = os.getenv("SPEECHMATICS_API_KEY", "").strip()
    return {"Authorization": f"Bearer {key}"}


def _transcription_config() -> dict:
    return {
        "type": "transcription",
        "transcription_config": {
            "language": os.getenv("SPEECHMATICS_LANGUAGE", "es"),
            "operating_point": os.getenv("SPEECHMATICS_OPERATING_POINT", "enhanced"),
        },
    }


def _extract_transcript(payload: dict) -> str:
    results = payload.get("results") or []
    parts: list[str] = []
    for item in results:
        if item.get("type") != "word":
            continue
        alts = item.get("alternatives") or []
        if alts and alts[0].get("content"):
            parts.append(str(alts[0]["content"]))
    if parts:
        return " ".join(parts).strip()
    # Formato alternativo (prediction)
    for item in results:
        if item.get("type") == "prediction":
            alts = item.get("alternatives") or []
            if alts and alts[0].get("content"):
                parts.append(str(alts[0]["content"]))
    return " ".join(parts).strip()


async def transcribir_audio(
    file_bytes: bytes,
    filename: str = "audio.webm",
    *,
    max_polls: int = 20,
    poll_interval: float = 1.5,
) -> dict:
    """
    Envía audio a Speechmatics y devuelve { ok, texto, job_id?, error? }.
    """
    if not speechmatics_configured():
        return {"ok": False, "error": "SPEECHMATICS_API_KEY no configurada en .env"}

    if not file_bytes:
        return {"ok": False, "error": "Archivo de audio vacío"}

    headers = _headers()
    config = _transcription_config()
    files = {
        "data_file": (filename, file_bytes, "application/octet-stream"),
        "config": (None, json.dumps(config), "application/json"),
    }

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                SPEECHMATICS_URL, headers=headers, files=files
            )
            if response.status_code != 201:
                logger.error("Speechmatics create job: %s", response.text[:300])
                return {
                    "ok": False,
                    "error": f"Speechmatics HTTP {response.status_code}",
                }

            job_id = response.json().get("id")
            if not job_id:
                return {"ok": False, "error": "Speechmatics no devolvió job id"}

            status_url = f"{SPEECHMATICS_URL}/{job_id}"
            for _ in range(max_polls):
                await asyncio.sleep(poll_interval)
                status_resp = await client.get(status_url, headers=headers)
                if status_resp.status_code != 200:
                    continue
                status = (status_resp.json().get("job") or {}).get("status")
                if status == "done":
                    transcript_resp = await client.get(
                        f"{status_url}/transcript",
                        headers={**headers, "Accept": "application/json"},
                    )
                    if transcript_resp.status_code != 200:
                        return {
                            "ok": False,
                            "error": "No se pudo descargar la transcripción",
                            "job_id": job_id,
                        }
                    texto = _extract_transcript(transcript_resp.json())
                    return {
                        "ok": True,
                        "texto": texto,
                        "job_id": job_id,
                        "vacio": not bool(texto.strip()),
                    }
                if status in ("rejected", "deleted", "expired"):
                    return {
                        "ok": False,
                        "error": f"Trabajo Speechmatics: {status}",
                        "job_id": job_id,
                    }

            return {
                "ok": False,
                "error": "Tiempo de espera agotado (Speechmatics)",
                "job_id": job_id,
            }
    except Exception as exc:
        logger.exception("Speechmatics pipeline")
        return {"ok": False, "error": str(exc)[:200]}


async def transcribir_audio_control(file_bytes: bytes, filename: str = "audio.webm") -> str:
    """Compatibilidad: retorna texto o mensaje de error."""
    result = await transcribir_audio(file_bytes, filename=filename)
    if result.get("ok"):
        return str(result.get("texto") or "")
    return f"Error: {result.get('error', 'transcripción fallida')}"
