"""Prueba TriggerWare y scrapers Bright Data (no imprime secretos)."""
import asyncio
import os
import sys

sys.path.insert(0, "src")
import bootstrap_env  # noqa: F401

from services import automation_service, bright_data, memory_service


async def main() -> None:
    print("=== TriggerWare ===")
    print("configurado:", automation_service.triggerware_configured())
    print("token_presente:", bool(os.getenv("TRIGGERWARE_TOKEN", "").strip()))
    print("webhook_presente:", bool(os.getenv("TRIGGERWARE_WEBHOOK_URL", "").strip()))
    print("url:", os.getenv("TRIGGERWARE_URL", "(default)"))

    res = await automation_service.disparar_evento(
        "security.test_ping",
        visitante="Prueba VigilOS",
        empresa="Hackathon Test",
        risk_card={
            "score_riesgo": 75,
            "nivel": "MEDIO",
            "recomendacion": "REVISION",
            "justificacion": "Ping de prueba desde test_triggerware_bright.py",
        },
        cedula="0000000001",
    )
    print("resultado_test:", res)

    print("\n=== Bright Data LinkedIn scraper ===")
    print("scrapers_habilitados:", bright_data.dataset_scrapers_enabled())
    print("linkedin_dataset_id:", bool(os.getenv("BRIGHT_DATA_LINKEDIN_DATASET_ID", "").strip()))
    sample = await bright_data.raspar_perfiles_linkedin(
        ["https://www.linkedin.com/in/example/"]
    )
    print("linkedin_status:", sample.get("status"))
    print("linkedin_modo:", sample.get("modo"))
    if sample.get("error"):
        print("linkedin_error:", str(sample.get("error"))[:200])
    if sample.get("data"):
        preview = sample["data"]
        if isinstance(preview, list):
            print("linkedin_filas:", len(preview))
        else:
            print("linkedin_keys:", list(preview.keys())[:8] if isinstance(preview, dict) else type(preview))

    print("\n=== Cognee ===")
    print("cognee_configurado:", memory_service.cognee_configured())


if __name__ == "__main__":
    asyncio.run(main())
