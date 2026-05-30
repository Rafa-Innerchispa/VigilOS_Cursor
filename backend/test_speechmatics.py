"""Prueba rápida Speechmatics (usa ~1 crédito)."""
import asyncio
import struct
import sys
import wave
from io import BytesIO
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from services.speech_service import speechmatics_configured, transcribir_audio


def _wav_1s_silence() -> bytes:
    buf = BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b"\x00\x00" * 16000)
    return buf.getvalue()


async def main() -> None:
    if not speechmatics_configured():
        print("FAIL: SPEECHMATICS_API_KEY vacía en .env")
        sys.exit(1)
    print("OK: key presente")
    audio = _wav_1s_silence()
    print("Enviando 1s de audio de prueba a Speechmatics...")
    result = await transcribir_audio(audio, filename="prueba.wav", max_polls=25)
    if result.get("ok"):
        texto = result.get("texto") or ""
        if result.get("vacio"):
            print("OK: Speechmatics conectado (audio sin palabras — prueba con voz real en la UI)")
        else:
            print(f"OK: Transcripción: {texto[:120]}")
        print(f"    job_id: {result.get('job_id')}")
        sys.exit(0)
    print(f"FAIL: {result.get('error')}")
    sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
