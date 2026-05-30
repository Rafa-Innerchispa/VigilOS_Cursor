import asyncio
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from services.aiml_client import get_aiml_client

CANDIDATES = [
    "gpt-4o-mini",
    "gpt-4o",
    "google/gemini-2.5-flash",
    "google/gemini-2.0-flash-001",
    "google/gemini-2.0-flash",
    "anthropic/claude-3-5-sonnet",
    "anthropic/claude-3.5-sonnet",
    "anthropic/claude-3-7-sonnet-latest",
    "anthropic/claude-sonnet-4",
]


async def main() -> None:
    client = get_aiml_client()
    for model in CANDIDATES:
        try:
            r = await client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": "Di solo: OK"}],
                max_tokens=8,
            )
            txt = (r.choices[0].message.content or "").strip()
            print(f"OK  {model} -> {txt[:30]}")
        except Exception as exc:
            print(f"FAIL {model} -> {type(exc).__name__}: {str(exc)[:100]}")


if __name__ == "__main__":
    asyncio.run(main())
