"""Crear incidencias en Jira Cloud (respaldo directo si TriggerWare ingest no responde)."""

from __future__ import annotations

import logging
import os
from typing import Any

import httpx

logger = logging.getLogger(__name__)

JIRA_SITE = os.getenv("JIRA_SITE", "").rstrip("/")
JIRA_EMAIL = os.getenv("JIRA_EMAIL", "").strip()
JIRA_API_TOKEN = os.getenv("JIRA_API_TOKEN", "").strip()
JIRA_PROJECT_KEY = os.getenv("JIRA_PROJECT_KEY", "KAN").strip()


def jira_direct_configured() -> bool:
    return bool(JIRA_SITE and JIRA_EMAIL and JIRA_API_TOKEN and JIRA_PROJECT_KEY)


def _adf_paragraph(text: str) -> dict:
    return {
        "type": "doc",
        "version": 1,
        "content": [
            {
                "type": "paragraph",
                "content": [{"type": "text", "text": (text or "")[:15000]}],
            }
        ],
    }


async def crear_incidencia_vigilos(
    *,
    summary: str,
    description: str,
    prioridad: str | None = None,
) -> dict[str, Any]:
    if not jira_direct_configured():
        return {
            "ok": False,
            "error": "Falta JIRA_SITE, JIRA_EMAIL, JIRA_API_TOKEN o JIRA_PROJECT_KEY en .env",
        }

    base = JIRA_SITE if JIRA_SITE.startswith("http") else f"https://{JIRA_SITE}"
    url = f"{base.rstrip('/')}/rest/api/3/issue"
    auth = (JIRA_EMAIL, JIRA_API_TOKEN)

    tipos = ["Task", "Tarea", "Story", "Historia"]
    last_err = ""
    async with httpx.AsyncClient(timeout=25.0) as client:
        for tipo in tipos:
            body = {
                "fields": {
                    "project": {"key": JIRA_PROJECT_KEY},
                    "summary": summary[:255],
                    "description": _adf_paragraph(description),
                    "issuetype": {"name": tipo},
                }
            }
            if prioridad:
                body["fields"]["priority"] = {"name": prioridad}
            try:
                r = await client.post(url, auth=auth, json=body)
                if r.status_code in (200, 201):
                    data = r.json()
                    key = data.get("key")
                    return {
                        "ok": True,
                        "via": "jira_api_directa",
                        "issue_key": key,
                        "issue_url": f"{base}/browse/{key}" if key else None,
                        "issuetype_usado": tipo,
                    }
                last_err = f"{tipo}: HTTP {r.status_code} {r.text[:300]}"
            except Exception as exc:
                last_err = str(exc)

    return {"ok": False, "error": last_err or "No se pudo crear el issue en Jira"}
