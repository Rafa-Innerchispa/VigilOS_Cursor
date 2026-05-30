"""Diagnóstico: Supabase, bridge Hikvision, AIML (sin gastar créditos en exceso)."""

import os

import httpx
from fastapi import APIRouter
from sqlalchemy import text

from database import REMOTE_DATABASE_URL, SessionRemote, remote_engine
from services.aiml_client import aiml_configured, intelligence_status, intelligence_via_aiml
from services.speech_service import speechmatics_configured
from services import automation_service, bright_data, memory_service
from services.jira_service import jira_direct_configured

router = APIRouter(tags=["sistema"])

LOCAL_BRIDGE_URL = os.getenv("LOCAL_BRIDGE_URL", "http://localhost:8081").rstrip("/")


@router.get("/sistema/diagnostico")
async def diagnostico_completo():
    out: dict = {
        "supabase": {"configurada": bool(REMOTE_DATABASE_URL), "conectada": False},
        "bridge": {"url": LOCAL_BRIDGE_URL, "activo": False},
        "aiml": intelligence_status(),
        "speechmatics": {"configurada": speechmatics_configured()},
        "cognee": {
            "configurada": memory_service.cognee_configured(),
            "dataset": os.getenv("COGNEE_DATASET", "vigilos_security"),
        },
        "triggerware": {
            "configurada": automation_service.triggerware_configured(),
            "webhook": bool(os.getenv("TRIGGERWARE_WEBHOOK_URL", "").strip()),
            "ingest_url": bool(os.getenv("TRIGGERWARE_INGEST_URL", "").strip()),
        },
        "jira": {
            "directo_configurado": jira_direct_configured(),
            "project_key": os.getenv("JIRA_PROJECT_KEY", "KAN"),
        },
        "bright_data_scrapers": bright_data.dataset_scrapers_enabled(),
        "recomendaciones": [],
    }

    # Supabase
    if not REMOTE_DATABASE_URL:
        out["recomendaciones"].append(
            "Falta REMOTE_DATABASE_URL en .env (use %40 si la clave termina en @)"
        )
    elif remote_engine and SessionRemote:
        try:
            db = SessionRemote()
            db.execute(text("SELECT 1"))
            db.close()
            out["supabase"]["conectada"] = True
            out["supabase"]["host"] = REMOTE_DATABASE_URL.split("@")[-1].split("/")[0][:80]
        except Exception as exc:
            out["supabase"]["error"] = str(exc)[:300]
            out["recomendaciones"].append(
                "Supabase: revise REMOTE_DATABASE_URL (PCD0ct0r2026%40@db....) y reinicie backend"
            )
    else:
        out["supabase"]["error"] = "Engine remoto no inicializado (URL inválida al arrancar)"

    # Bridge
    try:
        async with httpx.AsyncClient(timeout=6.0) as client:
            h = await client.get(f"{LOCAL_BRIDGE_URL}/health")
            out["bridge"]["activo"] = h.status_code == 200
            if h.status_code == 200:
                out["bridge"]["health"] = h.json()
            s = await client.get(f"{LOCAL_BRIDGE_URL}/snapshots")
            if s.status_code == 200:
                j = s.json()
                out["bridge"]["lpr_mock"] = (j.get("lpr") or {}).get("mock")
                out["bridge"]["puerta_mock"] = (j.get("puerta") or {}).get("mock")
    except Exception as exc:
        out["bridge"]["error"] = str(exc)[:200]
        out["recomendaciones"].append(
            "Bridge offline: ejecute iniciar_vigilos_cursor.bat o scripts\\run_bridge_cursor.bat"
        )

    if out["bridge"].get("lpr_mock") or out["bridge"].get("puerta_mock"):
        out["recomendaciones"].append(
            "Cámaras: bridge OK pero sin señal Hikvision — revise HIK_CAM_IP, HIK_USER, HIK_PASS en .env"
        )

    # AIML — solo configuración, sin llamada de pago
    if not aiml_configured():
        out["recomendaciones"].append("Falta AIML_API_KEY para el criterio hackathon")
    else:
        out["aiml"]["nota_creditos"] = (
            "Ingreso normal ≈ 4 llamadas multimodal + 1 texto por visita. "
            "Botón hackathon ≈ 3 modelos (caro). Use AIML_CREDITS_SAVER=true en demo."
        )

    if not speechmatics_configured():
        out["recomendaciones"].append(
            "Opcional hackathon voz: SPEECHMATICS_API_KEY en .env"
        )
    else:
        out["speechmatics"]["activo"] = True

    if intelligence_via_aiml():
        out["aiml"]["activo_en_garita"] = True

    out["listo"] = (
        out["supabase"].get("conectada", False)
        and out["bridge"].get("activo", False)
        and aiml_configured()
    )
    return out


@router.post("/sistema/sync-supabase")
async def forzar_sync_supabase():
    from services import db_sync

    return db_sync.run_sync()


@router.post("/sistema/test-integraciones")
async def test_integraciones():
    """Prueba TriggerWare (ping) y scraper LinkedIn (sandbox o live). Sin secretos en respuesta."""
    tw = await automation_service.disparar_evento(
        "security.test_ping",
        visitante="Prueba VigilOS",
        empresa="Test integraciones",
        risk_card={
            "score_riesgo": 70,
            "nivel": "MEDIO",
            "recomendacion": "REVISION",
            "justificacion": "Ping desde /sistema/test-integraciones",
        },
    )
    li = await bright_data.raspar_perfiles_linkedin(
        ["https://www.linkedin.com/in/example/"]
    )
    return {
        "triggerware": tw,
        "linkedin_scraper": {
            "status": li.get("status"),
            "modo": li.get("modo"),
            "fuente": li.get("fuente"),
            "aviso": li.get("aviso") or li.get("error") or li.get("details"),
        },
        "uso_triggerware_en_vigilos": [
            "Tras cada visita con riesgo MEDIO/ALTO se envía evento security.high_risk_detected",
            "Tras cada visita registrada: security.visit_registered",
            "Payload incluye visitante, empresa, score, justificación (para n8n/email/agente)",
        ],
        "linkedin_en_agente": (
            "Claude en hackathon puede llamar investigar_linkedin_visitante si hay URLs de perfil"
        ),
        "instagram": (
            "Herramienta buscar_presencia_redes (SERP Google). Scraper Instagram requiere dataset ID en consola Bright Data."
        ),
    }
