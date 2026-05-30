"""
Prueba AIML_API_KEY antes del hackathon:
  cd backend
  set PYTHONPATH=src
  ..\.venv\Scripts\python.exe test_aiml.py
"""
import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_ROOT / ".env")
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from services.aiml_client import MODEL_CLAUDE, MODEL_GEMINI, aiml_configured, get_aiml_client


async def main() -> None:
    if not aiml_configured():
        print("ERROR: AIML_API_KEY vacía en .env")
        sys.exit(1)

    client = get_aiml_client()
    print("Probando Gemini...")
    r1 = await client.chat.completions.create(
        model=MODEL_GEMINI,
        messages=[{"role": "user", "content": "Responde solo: OK_GEMINI"}],
        max_tokens=20,
    )
    print(" ", (r1.choices[0].message.content or "").strip())

    print("Probando Claude...")
    r2 = await client.chat.completions.create(
        model=MODEL_CLAUDE,
        messages=[{"role": "user", "content": "Responde solo: OK_CLAUDE"}],
        max_tokens=20,
    )
    print(" ", (r2.choices[0].message.content or "").strip())

    print("\nAIML_API_KEY OK para Gemini y Claude.")


if __name__ == "__main__":
    asyncio.run(main())
