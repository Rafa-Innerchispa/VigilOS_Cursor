"""
Validación integral VigilOS_Cursor (sin gastar créditos AIML en inferencias).
  cd backend
  set PYTHONPATH=src
  ..\.venv\Scripts\python.exe validar_sistema.py
"""
from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

import bootstrap_env  # noqa: F401

from services.aiml_client import aiml_configured, intelligence_via_aiml
from services.intelligence_ctx import gateway_label, set_intel_override, reset_intel_override


def check(name: str, ok: bool, detail: str = "") -> bool:
    mark = "OK" if ok else "FAIL"
    msg = f"  [{mark}] {name}"
    if detail:
        msg += f" — {detail}"
    print(msg)
    return ok


async def main() -> int:
    print("=" * 60)
    print("  VALIDACION VigilOS_Cursor")
    print("=" * 60)
    fails = 0

    fails += 0 if check(".env AIML_API_KEY", aiml_configured()) else 1
    fails += 0 if check("INTELLIGENCE_VIA_AIML activo", intelligence_via_aiml()) else 1
    fails += 0 if check("Bright Data token", bool(os.getenv("BRIGHT_DATA_TOKEN"))) else 1
    if os.getenv("SPEECHMATICS_API_KEY"):
        check("Speechmatics key", True)
    else:
        print("  [WARN] Speechmatics key — opcional (SPEECHMATICS_API_KEY)")
    fails += 0 if check("Supabase URL", bool(os.getenv("REMOTE_DATABASE_URL"))) else 1
    fails += 0 if check("Gemini directo (fallback)", bool(os.getenv("GEMINI_API_KEY"))) else 1

    # TriggerWare / Jira / URL pública (hackathon)
    tw_token = bool(os.getenv("TRIGGERWARE_TOKEN", "").strip())
    fails += 0 if check("TRIGGERWARE_TOKEN", tw_token) else 1
    public_url = os.getenv("VIGILOS_PUBLIC_URL", "").strip().rstrip("/")
    cf_named = bool(os.getenv("CLOUDFLARE_TUNNEL_TOKEN", "").strip())
    if public_url:
        stable = "trycloudflare" not in public_url
        check(
            "VIGILOS_PUBLIC_URL",
            True,
            f"{public_url[:60]} {'(fija)' if stable else '(temporal)'}",
        )
        if stable and not cf_named:
            print("  [WARN] URL fija sin CLOUDFLARE_TUNNEL_TOKEN — confirme tunel nombrado activo")
    else:
        print("  [WARN] VIGILOS_PUBLIC_URL — tunel nombrado o run_cloudflare_api_tunnel.bat")
    if cf_named:
        check("CLOUDFLARE_TUNNEL_TOKEN", True, "tunel nombrado (URL estable)")
    else:
        print("  [WARN] CLOUDFLARE_TUNNEL_TOKEN — use run_cloudflare_named_tunnel.bat para URL fija")

    band_key = bool(os.getenv("BAND_API_KEY", "").strip())
    if band_key:
        check("BAND_API_KEY", True)
        check("BAND_AGENT_UUID", bool(os.getenv("BAND_AGENT_UUID", "").strip()))
        check("BAND_AGENT_HANDLE", bool(os.getenv("BAND_AGENT_HANDLE", "").strip()))
    else:
        print("  [WARN] BAND_API_KEY — LabLab debe entregar clave para /agent/v1/*")
    trigger_name = os.getenv("TRIGGERWARE_TRIGGER_NAME", "alertas_criticas_vigilos")
    check("TRIGGERWARE_TRIGGER_NAME", bool(trigger_name), trigger_name)
    jira_ok = all(
        os.getenv(k, "").strip()
        for k in ("JIRA_SITE", "JIRA_EMAIL", "JIRA_API_TOKEN", "JIRA_PROJECT_KEY")
    )
    if jira_ok:
        check("Jira directo (.env completo)", True)
    else:
        print("  [WARN] Jira directo incompleto — Jira vía workflow TriggerWare (jira_issues)")

    fails += 0 if check(
        "Puertos Cursor (8001/5175/8081)",
        os.getenv("BACKEND_PORT", "8001") == "8001"
        and os.getenv("FRONTEND_PORT", "5175") == "5175",
        "no mezclar con VigilOS_Cloud :5173",
    ) else 1

    # Override header logic
    tok = set_intel_override("direct")
    try:
        fails += 0 if check("Override direct", not intelligence_via_aiml()) else 1
    finally:
        reset_intel_override(tok)
    tok2 = set_intel_override("aiml")
    try:
        fails += 0 if check("Override aiml", intelligence_via_aiml()) else 1
    finally:
        reset_intel_override(tok2)

    fails += 0 if check("Gateway label", gateway_label(True) == "aiml_api") else 1

    # Imports críticos
    try:
        from controllers import vision, visita, sistema, hackathon  # noqa: F401
        from services import gemini, bright_data, openai_client  # noqa: F401
        check("Imports backend", True)
    except Exception as exc:
        fails += 1
        check("Imports backend", False, str(exc)[:120])

    # Supabase ping (opcional si hay red)
    try:
        from sqlalchemy import text
        from database import SessionRemote, remote_engine

        if remote_engine and SessionRemote:
            db = SessionRemote()
            db.execute(text("SELECT 1"))
            db.close()
            check("Supabase conectada", True)
        else:
            check("Supabase engine", False, "no inicializado")
            fails += 1
    except Exception as exc:
        err = str(exc)[:100]
        if "translate host name" in err or "getaddrinfo" in err:
            print(f"  [WARN] Supabase conectada — sin red/DNS en este entorno (prueba en tu PC)")
        else:
            check("Supabase conectada", False, err)
            fails += 1

    # TestClient FastAPI (sin LLM)
    try:
        from fastapi.testclient import TestClient
        from main import app

        client = TestClient(app)
        h = client.get("/health")
        fails += 0 if check("/health status", h.status_code == 200) else 1
        if h.status_code == 200:
            j = h.json()
            intel = j.get("services", {}).get("inteligencia", {})
            fails += 0 if check("/health aiml_api_key", intel.get("aiml_api_key") is True) else 1
            fails += 0 if check("/health gateway aiml", "aimlapi" in str(intel.get("gateway", ""))) else 1

        v = client.post("/api/v1/vision/analizar", json={})
        fails += 0 if check("/vision sin fotos -> 400", v.status_code == 400) else 1

        d = client.get("/api/v1/sistema/diagnostico")
        fails += 0 if check("/sistema/diagnostico", d.status_code == 200) else 1

        tw = client.get("/api/v1/triggerware/estado")
        if tw.status_code == 200:
            tj = tw.json()
            fails += 0 if check(
                "/triggerware/estado token",
                tj.get("triggerware_token_configurado") is True,
            ) else 1
            if tj.get("url_custom_connector"):
                check("URL custom connector", True, str(tj["url_custom_connector"])[:70])
        else:
            fails += 1
            check("/triggerware/estado", False, str(tw.status_code))

        alerts = client.get("/api/v1/triggerware/security-alerts?limit=1")
        fails += 0 if check("/triggerware/security-alerts", alerts.status_code == 200) else 1

        sp = client.get("/api/v1/speech/status")
        fails += 0 if check("/speech/status", sp.status_code == 200) else 1

        band_key = os.getenv("BAND_API_KEY", "").strip()
        band_no_key = client.get("/agent/v1/alerts")
        fails += 0 if check(
            "/agent/v1/alerts sin clave -> 401/503",
            band_no_key.status_code in (401, 503),
            str(band_no_key.status_code),
        ) else 1
        gemini_ok = bool(os.getenv("GEMINI_API_KEY", "").strip()) or aiml_configured()
        check("Gemini/AIML para agente BAND", gemini_ok, "GEMINI_API_KEY o AIML_API_KEY en .env")

        if band_key:
            band_ok = client.get(
                "/agent/v1/alerts",
                headers={"X-API-Key": band_key},
            )
            fails += 0 if check("/agent/v1/alerts con X-API-Key", band_ok.status_code == 200) else 1
            band_sum = client.get(
                "/agent/v1/summary",
                headers={"X-API-Key": band_key},
            )
            fails += 0 if check("/agent/v1/summary", band_sum.status_code == 200) else 1
            band_q = client.post(
                "/agent/v1/query",
                headers={"X-API-Key": band_key},
                json={"question": "Resume el estado de seguridad del edificio"},
            )
            fails += 0 if check("/agent/v1/query", band_q.status_code == 200) else 1

        # Override header
        r_direct = client.get(
            "/health",
            headers={"X-Vigil-Inteligencia": "direct"},
        )
        if r_direct.status_code == 200:
            g = r_direct.json()["services"]["inteligencia"]["gateway"]
            fails += 0 if check("Header direct -> gateway direct", g == "direct") else 1
        else:
            fails += 1
            check("Header direct", False)

    except Exception as exc:
        fails += 1
        check("TestClient FastAPI", False, str(exc)[:120])

    print("=" * 60)
    if fails == 0:
        print("  RESULTADO: TODO OK")
    else:
        print(f"  RESULTADO: {fails} fallo(s) — revise .env y reinicie backend")
    print("=" * 60)
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
