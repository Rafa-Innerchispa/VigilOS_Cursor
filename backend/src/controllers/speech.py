"""API de voz — Speechmatics."""

from fastapi import APIRouter, File, HTTPException, UploadFile

from services.speech_service import speechmatics_configured, transcribir_audio

router = APIRouter(tags=["speech"])


@router.get("/speech/status")
async def speech_status():
    return {
        "speechmatics_configured": speechmatics_configured(),
        "provider": "speechmatics",
        "uso": "POST /api/v1/speech/transcribir (multipart audio)",
    }


@router.post("/speech/transcribir")
async def transcribir_voz(audio: UploadFile = File(...)):
    if not speechmatics_configured():
        raise HTTPException(
            status_code=503,
            detail="Configure SPEECHMATICS_API_KEY en .env",
        )
    data = await audio.read()
    if not data:
        raise HTTPException(status_code=400, detail="Archivo de audio vacío")

    filename = audio.filename or "audio.webm"
    result = await transcribir_audio(data, filename=filename)
    if not result.get("ok"):
        raise HTTPException(
            status_code=502,
            detail=result.get("error") or "Error en Speechmatics",
        )
    return {
        "texto": result["texto"],
        "job_id": result.get("job_id"),
        "fuente": "speechmatics",
    }
