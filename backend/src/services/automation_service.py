"""
TriggerWare (docs.triggerware.com): modelo oficial = BD local + trigger SQL + POST poll/deltas.
No hay ingesta HTTP pública; VigilOS inserta en security_alerts y consume /triggers/{name}/poll.
Webhook n8n opcional (TRIGGERWARE_WEBHOOK_URL).
"""

from __future__ import annotations

import logging
import os
from typing import Any

import httpx

logger = logging.getLogger(__name__)

TRIGGERWARE_TOKEN = os.getenv("TRIGGERWARE_TOKEN", "").strip()
TRIGGERWARE_API_BASE = (
    os.getenv("TRIGGERWARE_API_BASE", "").strip().rstrip("/")
    or "https://api.triggerware.com"
)
# Docs oficiales: cabecera Api-Key (no Bearer). LW_… suele ser la API key del panel.
TRIGGERWARE_AUTH_MODE = os.getenv("TRIGGERWARE_AUTH_MODE", "api-key").strip().lower()
TRIGGERWARE_LIVE_WORKFLOW_ID = os.getenv("TRIGGERWARE_LIVE_WORKFLOW_ID", "").strip()
_default_events = f"{TRIGGERWARE_API_BASE}/triggers"
TRIGGERWARE_EVENTS_URL = (
    os.getenv("TRIGGERWARE_INGEST_URL", "").strip()
    or os.getenv("TRIGGERWARE_URL", "").strip()
    or _default_events
).rstrip("/")
TRIGGERWARE_WEBHOOK_URL = os.getenv("TRIGGERWARE_WEBHOOK_URL", "").strip()
TRIGGERWARE_ENABLED = os.getenv("TRIGGERWARE_ENABLED", "true").lower() in (
    "1",
    "true",
    "yes",
)
JIRA_PROJECT_KEY = os.getenv("JIRA_PROJECT_KEY", "KAN").strip()
# Solo si TriggerWare falla y quieres demo de respaldo (no es el flujo hackathon)
JIRA_DIRECT_FALLBACK = os.getenv("TRIGGERWARE_JIRA_DIRECT_FALLBACK", "false").lower() in (
    "1",
    "true",
    "yes",
)
# polling (oficial) | push (legacy POST, suele 422) | both
TRIGGERWARE_MODE = os.getenv("TRIGGERWARE_MODE", "polling").strip().lower()
TRIGGERWARE_TRIGGER_NAME = os.getenv(
    "TRIGGERWARE_TRIGGER_NAME", "alertas_criticas_vigilos"
).strip()
TRIGGERS_API_BASE = f"{TRIGGERWARE_API_BASE}/triggers"

# Catálogo orientativo (configuración real en UI TriggerWare, no vía API pública documentada)
CONECTORES_HACKATHON = [
    {
        "id": "bizfile_search",
        "categoria": "Business",
        "uso_vigilos": "Verificar registro legal de empresa proveedora",
    },
    {
        "id": "sec_filings",
        "categoria": "Business",
        "uso_vigilos": "Señales regulatorias / reportes SEC del proveedor",
    },
    {
        "id": "jira_issues",
        "categoria": "Operations",
        "uso_vigilos": "Abrir ticket de seguridad si riesgo ALTO",
    },
    {
        "id": "github_issues",
        "categoria": "Operations",
        "uso_vigilos": "Incidencia en repo de operaciones del edificio",
    },
    {
        "id": "salesforce_opportunities",
        "categoria": "CRM",
        "uso_vigilos": "Notificar a administración / CRM del condominio",
    },
]

EVENTOS_VIGILOS = [
    {
        "id": "security.high_risk_detected",
        "cuando": "Risk card MEDIO/ALTO o score >= 60",
    },
    {
        "id": "security.visit_registered",
        "cuando": "Cada visita registrada en garita",
    },
    {
        "id": "security.test_ping",
        "cuando": "Botón de prueba en garita o POST /triggerware/probar",
    },
    {
        "id": "security.create_jira_incident",
        "cuando": "Botón «Guardar reporte en Jira» tras ingreso / risk card",
    },
]


def triggerware_configured() -> bool:
    return TRIGGERWARE_ENABLED and bool(TRIGGERWARE_TOKEN or TRIGGERWARE_WEBHOOK_URL)


def _auth_headers() -> dict[str, str]:
    headers: dict[str, str] = {"Content-Type": "application/json"}
    if TRIGGERWARE_AUTH_MODE == "bearer":
        headers["Authorization"] = f"Bearer {TRIGGERWARE_TOKEN}"
    else:
        headers["Api-Key"] = TRIGGERWARE_TOKEN
    return headers


def _post_urls_prioridad() -> list[str]:
    """URLs a probar en orden (ingesta explícita, workflow, URL general)."""
    urls: list[str] = []
    ingest = os.getenv("TRIGGERWARE_INGEST_URL", "").strip().rstrip("/")
    if ingest:
        urls.append(ingest)
    if TRIGGERWARE_LIVE_WORKFLOW_ID:
        wf = TRIGGERWARE_LIVE_WORKFLOW_ID.strip().strip("/")
        urls.append(f"{TRIGGERWARE_API_BASE}/triggers/{wf}/ingest")
        urls.append(f"https://api.triggerware.ai/triggers/{wf}/ingest")
    if TRIGGERWARE_EVENTS_URL and TRIGGERWARE_EVENTS_URL not in urls:
        urls.append(TRIGGERWARE_EVENTS_URL)
    return urls


async def _post_triggerware(json_body: dict[str, Any]) -> dict[str, Any]:
    if not TRIGGERWARE_TOKEN:
        return {"ok": False, "error": "TRIGGERWARE_TOKEN no configurado"}
    urls = _post_urls_prioridad()
    last: dict[str, Any] = {"ok": False, "urls_intentadas": urls}
    async with httpx.AsyncClient(timeout=25.0) as client:
        for url in urls:
            try:
                r = await client.post(url, headers=_auth_headers(), json=json_body)
                last = {
                    "ok": r.status_code < 400,
                    "status": r.status_code,
                    "url": url,
                    "respuesta": (r.text or "")[:500],
                }
                if r.status_code < 400:
                    return last
                if r.status_code == 401:
                    last["ayuda"] = (
                        "Use cabecera Api-Key (docs.triggerware.com). "
                        "TRIGGERWARE_TOKEN = API Key del panel (suele empezar por LW_)."
                    )
                elif r.status_code == 404:
                    last["ayuda"] = (
                        "Ruta /ingest no encontrada en API pública. "
                        "Pida al sponsor la URL completa de Live Workflow o use TRIGGERWARE_INGEST_URL."
                    )
                elif r.status_code == 422:
                    last["ayuda"] = (
                        "POST /triggers crea triggers programados (campo name), no eventos VigilOS. "
                        "Configure Live Workflow en consola y TRIGGERWARE_INGEST_URL con la URL exacta."
                    )
            except Exception as exc:
                last = {"ok": False, "error": str(exc), "url": url}
    last["urls_intentadas"] = urls
    return last


async def verificar_token_triggerware() -> dict[str, Any]:
    """Valida API key contra GET /api-keys (docs oficiales)."""
    if not TRIGGERWARE_TOKEN:
        return {"ok": False, "error": "TRIGGERWARE_TOKEN vacío"}
    check_url = f"{TRIGGERWARE_API_BASE}/api-keys"
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            r = await client.get(check_url, headers=_auth_headers())
            return {
                "ok": r.status_code == 200,
                "status": r.status_code,
                "url": check_url,
                "auth": TRIGGERWARE_AUTH_MODE,
                "modo": TRIGGERWARE_MODE,
                "trigger_name": TRIGGERWARE_TRIGGER_NAME,
                "detalle": (r.text or "")[:300],
                "nota": (
                    "Flujo oficial: INSERT security_alerts → TriggerWare trigger SQL → "
                    f"POST {TRIGGERS_API_BASE}/{{name}}/poll (Api-Key)."
                ),
            }
    except Exception as exc:
        return {"ok": False, "error": str(exc), "url": check_url}


def _parse_delta_row(row: Any) -> dict[str, Any]:
    if isinstance(row, dict):
        return {
            "id": row.get("id"),
            "visitante": row.get("visitante") or row.get("visitor_name", ""),
            "empresa": row.get("empresa") or row.get("empresa_proveedor", ""),
            "justificacion": row.get("justificacion") or row.get("reporte", ""),
            "nivel_riesgo": row.get("nivel_riesgo") or row.get("nivel", ""),
            "score_riesgo": row.get("score_riesgo"),
        }
    if isinstance(row, (list, tuple)) and len(row) >= 4:
        return {
            "id": row[0],
            "visitante": row[1],
            "empresa": row[2],
            "justificacion": row[3],
            "nivel_riesgo": row[4] if len(row) > 4 else "",
            "score_riesgo": row[5] if len(row) > 5 else None,
        }
    return {"raw": row}


async def poll_trigger_deltas(trigger_name: str | None = None) -> dict[str, Any]:
    """
    POST /triggers/{name}/poll — consume filas nuevas (added) desde TriggerWare.
    docs.triggerware.com/triggers
    """
    if not TRIGGERWARE_TOKEN:
        return {"ok": False, "error": "TRIGGERWARE_TOKEN no configurado"}
    name = (trigger_name or TRIGGERWARE_TRIGGER_NAME or "").strip()
    if not name:
        return {"ok": False, "error": "TRIGGERWARE_TRIGGER_NAME vacío"}

    url = f"{TRIGGERS_API_BASE}/{name}/poll"
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.post(url, headers=_auth_headers())
            if r.status_code == 404:
                return {
                    "ok": False,
                    "status": 404,
                    "url": url,
                    "error": f"Trigger '{name}' no existe en TriggerWare",
                    "ayuda": (
                        "Cree el trigger en console.triggerware.ai apuntando a security_alerts "
                        "o use POST /triggerware/crear-trigger-ejemplo."
                    ),
                }
            if r.status_code >= 400:
                return {
                    "ok": False,
                    "status": r.status_code,
                    "url": url,
                    "respuesta": (r.text or "")[:500],
                }
            data = r.json() if r.content else {}
            added = data.get("added") or []
            deleted = data.get("deleted") or []
            parsed = [_parse_delta_row(row) for row in added]
            return {
                "ok": True,
                "status": r.status_code,
                "url": url,
                "trigger": name,
                "added": parsed,
                "deleted_count": len(deleted),
                "hay_novedades": len(added) > 0,
            }
    except Exception as exc:
        return {"ok": False, "error": str(exc), "url": url}


async def procesar_deltas_y_jira(
    trigger_name: str | None = None,
    *,
    crear_jira_si_delta: bool = False,
) -> dict[str, Any]:
    """Poll + log; Jira lo ejecuta el panel TriggerWare o fallback opcional."""
    poll = await poll_trigger_deltas(trigger_name)
    if not poll.get("ok"):
        return poll

    procesadas: list[dict[str, Any]] = []
    for delta in poll.get("added") or []:
        visitante = str(delta.get("visitante") or "Visitante")
        empresa = str(delta.get("empresa") or "Empresa")
        justificacion = str(delta.get("justificacion") or "")
        logger.info(
            "TriggerWare delta: %s (%s) — %s",
            visitante,
            empresa,
            justificacion[:120],
        )
        item: dict[str, Any] = {"delta": delta, "jira": None}
        if crear_jira_si_delta and JIRA_DIRECT_FALLBACK:
            from services.jira_service import crear_incidencia_vigilos, jira_direct_configured

            if jira_direct_configured():
                summary = f"[VigilOS] ALTO — {visitante} ({empresa})"[:240]
                desc = justificacion or f"Alerta desde poll TriggerWare ({empresa})"
                item["jira"] = await crear_incidencia_vigilos(
                    summary=summary, description=desc
                )
        procesadas.append(item)

    resumen = construir_resumen_ejecutivo_triggerware(
        alerta_local={"ok": True, "motivo": "solo_sincronizar"},
        poll=poll,
        tunnel=None,
        contexto="boton_sincronizar",
    )
    return {
        **poll,
        "procesadas": procesadas,
        "resumen_ejecutivo": resumen,
        "mensaje": (
            f"{len(procesadas)} delta(s) consumidos."
            if procesadas
            else "Sin deltas nuevos (TriggerWare ya los consumió o el trigger no ve la BD)."
        ),
    }


DEFAULT_TRIGGER_QUERY_ENGLISH = (
    "Get the latest rows from the security_alerts table where nivel_riesgo is "
    "ALTO or MEDIO, including id, visitante, empresa, and justificacion, "
    "ordered by created_at descending, limit 50"
)


async def crear_trigger_ejemplo(
    *,
    name: str | None = None,
    schedule: int = 300,
    query_english: str | None = None,
) -> dict[str, Any]:
    """
    Crea trigger programado vía POST /triggers.
    El campo query debe ser inglés natural (el LLM de TriggerWare genera el SQL).
    No enviar SELECT crudo — responde «Model did not produce a query».
    """
    if not TRIGGERWARE_TOKEN:
        return {"ok": False, "error": "TRIGGERWARE_TOKEN no configurado"}
    trigger_name = (name or TRIGGERWARE_TRIGGER_NAME or "").strip()
    if not trigger_name:
        return {"ok": False, "error": "nombre de trigger vacío"}

    description = (query_english or DEFAULT_TRIGGER_QUERY_ENGLISH).strip()
    if description.lower().lstrip().startswith("select "):
        return {
            "ok": False,
            "error": "query_parece_sql_crudo",
            "ayuda": (
                "Use descripción en inglés, no SELECT. Ejemplo: "
                + DEFAULT_TRIGGER_QUERY_ENGLISH
            ),
        }

    sched = int(schedule)
    # API acepta «prompt» O («query» + schedule). query sin language se parsea como SQL → error.
    payloads: list[dict[str, Any]] = [
        {
            "name": trigger_name,
            "prompt": (
                f"Run every {sched} seconds. {description}"
            ),
            "schedule": sched,
        },
        {
            "name": trigger_name,
            "language": "english",
            "query": description,
            "schedule": sched,
        },
    ]

    last: dict[str, Any] = {"ok": False}
    try:
        async with httpx.AsyncClient(timeout=90.0) as client:
            for body in payloads:
                r = await client.post(
                    TRIGGERS_API_BASE,
                    headers=_auth_headers(),
                    json=body,
                )
                last = {
                    "ok": r.status_code < 400,
                    "status": r.status_code,
                    "url": TRIGGERS_API_BASE,
                    "body_enviado": body,
                    "respuesta": (r.text or "")[:800],
                }
                if r.status_code < 400:
                    try:
                        data = r.json()
                        if isinstance(data, dict) and data.get("query"):
                            last["sql_generado"] = data.get("query")
                    except Exception:
                        pass
                    return last
                detail = (r.text or "").lower()
                if "model did not produce" in detail:
                    last["ayuda"] = (
                        "El LLM de TriggerWare no conoce la tabla security_alerts. "
                        "En console.triggerware.ai conecte la BD de VigilOS (SQLite/Postgres/Supabase) "
                        "o cree el trigger manualmente en el panel con la misma frase en inglés."
                    )
                elif "parsingerror" in detail or "parseexception" in detail:
                    last["ayuda"] = (
                        "No envíe SQL en query; use inglés natural o el campo prompt."
                    )
            return last
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _payload_evento(
    event_name: str,
    *,
    visitante: str,
    empresa: str,
    risk_card: dict[str, Any],
    cedula: str | None = None,
    placa: str | None = None,
    visita_id: str | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "event_name": event_name,
        "source": "vigilos",
        "payload": {
            "visitante": visitante,
            "empresa": empresa,
            "cedula": cedula,
            "placa": placa,
            "visita_id": visita_id,
            "score_riesgo": risk_card.get("score_riesgo", 0),
            "nivel": risk_card.get("nivel") or risk_card.get("nivel_riesgo"),
            "recomendacion": risk_card.get("recomendacion") or risk_card.get("decision"),
            "justificacion": risk_card.get("justificacion") or risk_card.get("reporte_guardia"),
            "alertas_criticas": risk_card.get("alertas_criticas", []),
            **(extra or {}),
        },
    }


async def disparar_evento(
    event_name: str,
    *,
    visitante: str,
    empresa: str,
    risk_card: dict[str, Any],
    cedula: str | None = None,
    placa: str | None = None,
    visita_id: str | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Envía evento a TriggerWare API y/o webhook (n8n, Slack, etc.)."""
    if not triggerware_configured():
        return {"ok": False, "motivo": "triggerware_no_configurado"}

    body = _payload_evento(
        event_name,
        visitante=visitante,
        empresa=empresa,
        risk_card=risk_card,
        cedula=cedula,
        placa=placa,
        visita_id=visita_id,
        extra=extra,
    )
    resultados: dict[str, Any] = {"ok": False, "canales": [], "url": TRIGGERWARE_EVENTS_URL}

    if TRIGGERWARE_WEBHOOK_URL:
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                r = await client.post(TRIGGERWARE_WEBHOOK_URL, json=body)
                resultados["canales"].append(
                    {"tipo": "webhook", "status": r.status_code, "ok": r.status_code < 400}
                )
                if r.status_code < 400:
                    resultados["ok"] = True
        except Exception as exc:
            resultados["canales"].append({"tipo": "webhook", "error": str(exc)})

    if TRIGGERWARE_TOKEN:
        tw_post = await _post_triggerware(body)
        canal = {
            "tipo": "triggerware_events_api",
            "status": tw_post.get("status"),
            "ok": tw_post.get("ok", False),
            "hint": tw_post.get("respuesta") or tw_post.get("error"),
            "url": tw_post.get("url"),
        }
        resultados["canales"].append(canal)
        if tw_post.get("ok"):
            resultados["ok"] = True
        elif tw_post.get("ayuda"):
            resultados["ayuda"] = tw_post["ayuda"]

    if resultados["ok"]:
        logger.info("TriggerWare: evento %s para %s", event_name, empresa)
    return resultados


async def disparar_flujo_por_alto_riesgo(
    visitante: str,
    empresa: str,
    risk_card: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Modo polling: la alerta ya está en security_alerts; solo hace poll de deltas.
    Modo push/both: además intenta POST legacy (webhook si está configurado).
    """
    from services.security_alert_service import es_riesgo_elevado

    if not es_riesgo_elevado(risk_card):
        return {"ok": False, "motivo": "riesgo_bajo_sin_automatizacion"}

    resultado: dict[str, Any] = {"ok": True, "modo": TRIGGERWARE_MODE}

    if TRIGGERWARE_MODE in ("polling", "both"):
        resultado["poll"] = await procesar_deltas_y_jira()

    if TRIGGERWARE_MODE in ("push", "both"):
        push = await disparar_evento(
            "security.high_risk_detected",
            visitante=visitante,
            empresa=empresa,
            risk_card=risk_card,
            **kwargs,
        )
        resultado["push"] = push
        resultado["ok"] = resultado.get("ok", False) or push.get("ok", False)

    return resultado


def estado_integracion_triggerware() -> dict[str, Any]:
    """Checklist para demo: qué está listo sin abrir paneles externos."""
    from services.jira_service import jira_direct_configured

    public = os.getenv("VIGILOS_PUBLIC_URL", "").strip().rstrip("/")
    connector_path = "/api/v1/triggerware/security-alerts"
    return {
        "modo": TRIGGERWARE_MODE,
        "trigger_name": TRIGGERWARE_TRIGGER_NAME,
        "triggerware_token_configurado": bool(TRIGGERWARE_TOKEN),
        "vigilos_public_url": public or None,
        "url_custom_connector": f"{public}{connector_path}" if public else None,
        "cloudflare_tunnel_token_en_env": bool(os.getenv("CLOUDFLARE_TUNNEL_TOKEN", "").strip()),
        "nota_cloudflare": (
            "En VigilOS_Cursor el túnel NO arranca solo. VigilOS_Cloud usa cloudflared al puerto 5173 "
            "(móvil/cámara QR). Para TriggerWare ejecute scripts/run_cloudflare_api_tunnel.bat "
            "(puerto 8001) y pegue la URL https en VIGILOS_PUBLIC_URL."
        ),
        "hikvision_bridge": {
            "puerto": 8081,
            "expuesto_internet": False,
            "motivo": "Cámaras en red local; no pasan por Cloudflare.",
        },
        "supabase": (
            "VigilOS replica datos si REMOTE_DATABASE_URL está bien. "
            "TriggerWare NO lee Supabase solo porque esté en la nube; "
            "use custom connector HTTP a VigilOS o pregunte al sponsor por Postgres."
        ),
        "pasos_viernes": [
            "1. iniciar_vigilos_cursor.bat (garita local, sin cambios)",
            "2. scripts/run_cloudflare_api_tunnel.bat → copiar URL a VIGILOS_PUBLIC_URL en .env",
            "3. TriggerWare custom connector → esa URL + /api/v1/triggerware/security-alerts",
            "4. Crear trigger alertas_criticas_vigilos en panel",
            "5. Garita → Probar TriggerWare + Sincronizar (poll)",
        ],
        "jira_direct_fallback": JIRA_DIRECT_FALLBACK,
        "jira_direct_configurado": jira_direct_configured(),
        "que_hace_cada_pieza": {
            "security_alerts": "VigilOS escribe aquí cuando hay riesgo ALTO/MEDIO (o al pulsar Probar).",
            "custom_connector": "TriggerWare lee esas filas desde su nube (URL del túnel).",
            "trigger": "Cada ~5 min (o al ejecutarse) compara alertas y lanza workflows.",
            "poll": "VigilOS pregunta a TriggerWare qué deltas hubo (botón Sincronizar).",
            "jira_issues": "El ticket Jira lo crea el WORKFLOW en TriggerWare, no garita por defecto.",
        },
    }


def guia_conectar_base_datos() -> dict[str, Any]:
    """
    Cómo enlazar VigilOS ↔ TriggerWare. No es middleware aparte: conector Postgres o HTTP.
    """
    from database import REMOTE_DATABASE_URL, database_info

    info = database_info()
    return {
        "resumen": (
            "TriggerWare no lee vigilos_cursor.db en tu PC por sí solo. "
            "Debe ver security_alerts vía conector Postgres (Supabase) o custom connector HTTP."
        ),
        "no_es_middleware": (
            "No hace falta un servidor intermedio propio. Opción A = Postgres en TriggerWare; "
            "Opción B = GET /api/v1/triggerware/security-alerts como fuente para custom connector."
        ),
        "vigilos_hoy": info,
        "supabase_configurada": bool(REMOTE_DATABASE_URL),
        "opcion_a_recomendada_supabase": {
            "titulo": "Supabase + conector Postgres (mejor para hackathon)",
            "pasos": [
                "1. En .env: REMOTE_DATABASE_URL apuntando a Supabase (ya lo tienes en VigilOS_Cursor).",
                "2. Reinicia backend → security_alerts se replica a Supabase (db_sync).",
                "3. console.triggerware.ai → Connector Catalog → instala postgres (o postgresql).",
                "4. Config del conector: host db.cbkdvwqoszqercmrjygh.supabase.co, user postgres, "
                "password, database postgres, SSL on.",
                "5. Crea trigger en inglés sobre tabla security_alerts.",
                "6. VigilOS: visita ALTO → poll POST /api/v1/triggerware/poll.",
            ],
            "nota": "Usa la connection string de Supabase → Project Settings → Database.",
        },
        "opcion_b_solo_local": {
            "titulo": "Custom connector HTTP (si no usas Supabase)",
            "pasos": [
                "1. Expón VigilOS con túnel (ngrok/cloudflare) hacia tu :8001.",
                "2. TriggerWare → Custom Connectors → API que llame GET .../triggerware/security-alerts.",
                "3. Trigger en inglés sobre ese conector virtual.",
            ],
            "endpoint_vigilos": "/api/v1/triggerware/security-alerts",
        },
        "opcion_c_panel": {
            "titulo": "Preguntar al sponsor TriggerWare",
            "pregunta": "¿Cómo registramos SQLite local o Supabase para que el LLM vea security_alerts?",
        },
        "sqlite_local": {
            "ruta": "backend/vigilos_cursor.db",
            "acceso_triggerware": "No directo desde la nube; use Supabase o HTTP.",
        },
    }


async def info_triggerware() -> dict[str, Any]:
    return {
        "configurado": triggerware_configured(),
        "token_presente": bool(TRIGGERWARE_TOKEN),
        "webhook_configurado": bool(TRIGGERWARE_WEBHOOK_URL),
        "url_eventos_api": TRIGGERWARE_EVENTS_URL,
        "jira_project_key": JIRA_PROJECT_KEY,
        "verificacion_token": await verificar_token_triggerware()
        if TRIGGERWARE_TOKEN
        else {"ok": False, "error": "sin token"},
        "modo": TRIGGERWARE_MODE,
        "trigger_name": TRIGGERWARE_TRIGGER_NAME,
        "flujo_oficial": (
            "1) VigilOS INSERT security_alerts (SQLite). "
            "2) TriggerWare trigger SQL monitorea la tabla. "
            "3) VigilOS POST /triggers/{name}/poll (Api-Key) consume deltas. "
            "4) Jira vía conector jira_issues en panel TriggerWare."
        ),
        "auth_oficial": "Cabecera Api-Key (docs.triggerware.com/account).",
        "tabla_local": "security_alerts (id, visitante, empresa, nivel_riesgo, justificacion, …)",
        "sql_trigger_ejemplo_ingles": DEFAULT_TRIGGER_QUERY_ENGLISH,
        "eventos_vigilos": EVENTOS_VIGILOS,
        "conectores_catalogo": CONECTORES_HACKATHON,
        "modelo_integracion": {
            "paso_1_vigilos": "INSERT en security_alerts tras risk card ALTO/MEDIO.",
            "paso_2_triggerware": (
                "Crear trigger en panel o POST /api/v1/triggerware/crear-trigger-ejemplo "
                f"(nombre: {TRIGGERWARE_TRIGGER_NAME})."
            ),
            "paso_3_poll": "POST /api/v1/triggerware/poll desde garita o tras cada visita.",
            "paso_4_jira": "Conector jira_issues en TriggerWare (no POST ingest desde VigilOS).",
            "conectar_bd": "GET /api/v1/triggerware/guia-conectar-bd",
        },
        "guia_conectar_bd": guia_conectar_base_datos(),
    }


async def _verificar_url_publica_vigilos() -> dict[str, Any]:
    """Comprueba que el túnel/URL pública responde (custom connector)."""
    public = os.getenv("VIGILOS_PUBLIC_URL", "").strip().rstrip("/")
    if not public:
        return {
            "ok": False,
            "motivo": "VIGILOS_PUBLIC_URL vacío — ejecute run_cloudflare_api_tunnel.bat",
        }
    url = f"{public}/api/v1/triggerware/security-alerts?limit=1"
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            r = await client.get(url)
            return {
                "ok": r.status_code == 200,
                "status": r.status_code,
                "url": url,
                "motivo": "TriggerWare puede leer alertas vía custom connector"
                if r.status_code == 200
                else f"HTTP {r.status_code} — actualice URL del túnel en panel y .env",
            }
    except Exception as exc:
        return {
            "ok": False,
            "url": url,
            "error": str(exc),
            "motivo": "Túnel caído o URL antigua. Vuelva a ejecutar run_cloudflare_api_tunnel.bat",
        }


def construir_resumen_ejecutivo_triggerware(
    *,
    alerta_local: dict[str, Any],
    poll: dict[str, Any],
    tunnel: dict[str, Any] | None = None,
    contexto: str = "prueba",
) -> dict[str, Any]:
    """
    Texto claro para garita/lobby: qué hizo VigilOS vs qué debe hacer TriggerWare (Jira en panel).
    """
    from services.jira_service import jira_direct_configured

    pasos: list[dict[str, Any]] = []

    if alerta_local.get("ok"):
        pasos.append(
            {
                "paso": 1,
                "titulo": "Alerta guardada en VigilOS",
                "ok": True,
                "detalle": (
                    f"ID {alerta_local.get('alerta_id')} · nivel {alerta_local.get('nivel_riesgo')} "
                    f"· tabla security_alerts (SQLite + Supabase si está configurado)."
                ),
            }
        )
    else:
        pasos.append(
            {
                "paso": 1,
                "titulo": "Alerta en VigilOS",
                "ok": False,
                "detalle": alerta_local.get("motivo") or alerta_local.get("error") or "No insertada",
            }
        )

    if tunnel is not None:
        pasos.append(
            {
                "paso": 2,
                "titulo": "URL pública (custom connector)",
                "ok": bool(tunnel.get("ok")),
                "detalle": tunnel.get("motivo") or tunnel.get("error") or tunnel.get("url", ""),
            }
        )

    poll_ok = bool(poll.get("ok"))
    hay = bool(poll.get("hay_novedades"))
    added = poll.get("added") or []
    if poll_ok and hay:
        pasos.append(
            {
                "paso": 3,
                "titulo": "Poll TriggerWare",
                "ok": True,
                "detalle": (
                    f"{len(added)} delta(s) recibidos — TriggerWare ya procesó filas nuevas. "
                    "Revise workflows en console.triggerware.ai (Runs)."
                ),
                "deltas": added[:5],
            }
        )
    elif poll_ok:
        pasos.append(
            {
                "paso": 3,
                "titulo": "Poll TriggerWare",
                "ok": True,
                "detalle": (
                    "Poll OK, sin deltas nuevos. Normal si: (a) el trigger aún no corrió "
                    f"(programado ~cada 5 min), (b) TriggerWare ya consumió la fila, o "
                    "(c) el trigger no lee la misma fuente que el custom connector."
                ),
            }
        )
    else:
        pasos.append(
            {
                "paso": 3,
                "titulo": "Poll TriggerWare",
                "ok": False,
                "detalle": poll.get("error") or poll.get("ayuda") or poll.get("respuesta") or "Error en poll",
            }
        )

    jira_direct = jira_direct_configured()
    pasos.append(
        {
            "paso": 4,
            "titulo": "Ticket Jira",
            "ok": jira_direct and JIRA_DIRECT_FALLBACK,
            "detalle": (
                f"VigilOS creará ticket directo en Jira ({JIRA_PROJECT_KEY}) "
                "porque TRIGGERWARE_JIRA_DIRECT_FALLBACK=true y JIRA_* están en .env."
                if jira_direct and JIRA_DIRECT_FALLBACK
                else (
                    "El ticket Jira lo crea el WORKFLOW en TriggerWare (conector jira_issues), "
                    "no la pantalla de garita. Tras el trigger, abra console.triggerware.ai → Runs / Jira."
                    if poll_ok
                    else "Configure poll y trigger antes de esperar Jira."
                )
            ),
        }
    )

    mensaje_corto = pasos[0]["detalle"] if pasos else "Sin datos"
    if len(pasos) > 2 and pasos[2].get("ok"):
        mensaje_corto += " · Poll OK."
    if hay:
        mensaje_corto += f" · {len(added)} delta(s)."

    return {
        "contexto": contexto,
        "mensaje_corto": mensaje_corto,
        "pasos": pasos,
        "donde_ver_jira": (
            f"https://{os.getenv('JIRA_SITE', '').replace('https://', '').strip('/')}/browse/{JIRA_PROJECT_KEY}"
            if jira_direct and os.getenv("JIRA_SITE")
            else "console.triggerware.ai → su workflow con conector jira_issues → pestaña Runs",
        ),
        "donde_ver_alertas_local": "/api/v1/triggerware/security-alerts",
        "nota_hackathon": (
            "VigilOS = origen de alertas + poll. TriggerWare = cerebro (trigger + conectores). "
            "Custom connector = puente para que TriggerWare lea sus alertas sin Postgres en catálogo."
        ),
    }


async def probar_evento_demo(
    *,
    empresa: str,
    visitante: str,
    nivel: str = "ALTO",
    evento: str = "security.high_risk_detected",
    conector_sugerido: str = "bizfile_search",
    cedula: str | None = None,
    placa: str | None = None,
) -> dict[str, Any]:
    nivel_u = (nivel or "ALTO").upper()
    score = {"BAJO": 25, "MEDIO": 65, "ALTO": 88}.get(nivel_u, 70)
    risk_card = {
        "score_riesgo": score,
        "nivel": nivel_u,
        "recomendacion": "REVISION" if nivel_u != "BAJO" else "ACCESO",
        "justificacion": (
            f"Prueba TriggerWare — empresa {empresa}. "
            f"Conector sugerido para la regla del panel: {conector_sugerido}."
        ),
        "alertas_criticas": [] if nivel_u == "BAJO" else ["prueba_hackathon"],
    }
    extra = {
        "conector_sugerido": conector_sugerido,
        "empresa_busqueda": empresa,
        "modo": "demo_boton_garita",
    }
    from services.security_alert_service import registrar_alerta_desde_risk_card

    alerta = registrar_alerta_desde_risk_card(
        visitante=visitante,
        empresa=empresa,
        risk_card=risk_card,
        cedula=cedula,
        placa=placa,
    )
    tunnel = await _verificar_url_publica_vigilos()
    poll = await procesar_deltas_y_jira()
    envio_push = None
    if TRIGGERWARE_MODE in ("push", "both"):
        envio_push = await disparar_evento(
            evento,
            visitante=visitante,
            empresa=empresa,
            risk_card=risk_card,
            cedula=cedula,
            placa=placa,
            extra=extra,
        )
    from services.security_alert_service import listar_alertas_recientes

    resumen = construir_resumen_ejecutivo_triggerware(
        alerta_local=alerta,
        poll=poll,
        tunnel=tunnel,
        contexto="boton_probar",
    )
    return {
        "modo": TRIGGERWARE_MODE,
        "alerta_local": alerta,
        "poll": poll,
        "tunnel": tunnel,
        "ultimas_alertas": listar_alertas_recientes(limit=5),
        "resumen_ejecutivo": resumen,
        "envio_push_legacy": envio_push,
        "conector_sugerido": conector_sugerido,
        "risk_card_prueba": risk_card,
        "siguiente_paso_jurado": resumen.get("nota_hackathon"),
        "info": await info_triggerware(),
    }


async def enviar_jira_create_issue_triggerware(
    *,
    summary: str,
    description: str,
    project_key: str | None = None,
    visitante: str = "",
    empresa: str = "",
) -> dict[str, Any]:
    """
    Formato documentado para TriggerWare → conector jira_issues.
    event_name: jira.create_issue (no security.create_jira_incident).
    """
    if not TRIGGERWARE_TOKEN:
        return {"ok": False, "error": "TRIGGERWARE_TOKEN no configurado"}

    pk = (project_key or JIRA_PROJECT_KEY or "KAN").upper()
    body = {
        "event_name": "jira.create_issue",
        "source": "vigilos",
        "project_key": pk,
        "summary": summary[:255],
        "description": description[:15000],
        "visitante": visitante,
        "empresa": empresa,
    }
    out = await _post_triggerware(body)
    out["body_enviado"] = body
    return out


async def guardar_reporte_en_jira(
    *,
    visitante: str,
    empresa: str,
    reporte: str,
    score: int | None = None,
    nivel: str | None = None,
    decision: str | None = None,
    cedula: str | None = None,
    placa: str | None = None,
    visita_id: str | None = None,
) -> dict[str, Any]:
    """Flujo polling: INSERT security_alerts → poll deltas → Jira en panel TriggerWare."""
    from services.jira_service import crear_incidencia_vigilos, jira_direct_configured
    from services.security_alert_service import registrar_alerta_manual

    nivel_u = (nivel or "MEDIO").upper()
    score_n = int(score or 0)
    summary = f"[VigilOS] {nivel_u} — {visitante} ({empresa})"[:240]
    description = (
        f"Reporte VigilOS\n\n"
        f"Visitante: {visitante}\n"
        f"Empresa: {empresa}\n"
        f"Cédula: {cedula or 'N/A'}\n"
        f"Placa: {placa or 'N/A'}\n"
        f"Visita ID: {visita_id or 'N/A'}\n"
        f"Score: {score_n}\n"
        f"Nivel: {nivel_u}\n"
        f"Decisión: {decision or 'N/A'}\n\n"
        f"---\n{reporte or 'Sin reporte textual'}"
    )

    alerta = registrar_alerta_manual(
        visitante=visitante,
        empresa=empresa,
        reporte=description,
        nivel=nivel_u,
        score=score_n,
        cedula=cedula,
        placa=placa,
        visita_id=visita_id,
    )
    poll = await procesar_deltas_y_jira(crear_jira_si_delta=JIRA_DIRECT_FALLBACK)

    resultado: dict[str, Any] = {
        "via": "security_alerts + triggerware_poll",
        "alerta_local": alerta,
        "poll": poll,
        "ok": alerta.get("ok", False),
        "mensaje": "",
    }

    if poll.get("hay_novedades"):
        resultado["ok"] = True
        resultado["mensaje"] = (
            f"Alerta guardada y {len(poll.get('added') or [])} delta(s) consumidos. "
            f"Jira ({JIRA_PROJECT_KEY}) lo procesa el conector en TriggerWare."
        )
    elif alerta.get("ok"):
        resultado["mensaje"] = (
            "Alerta guardada en security_alerts. Poll sin deltas nuevos: "
            "conecte la BD de VigilOS en TriggerWare o espere el schedule del trigger."
        )
    else:
        resultado["mensaje"] = alerta.get("error") or "No se pudo registrar la alerta local."

    if JIRA_DIRECT_FALLBACK and jira_direct_configured() and not poll.get("hay_novedades"):
        jira = await crear_incidencia_vigilos(summary=summary, description=description)
        resultado["jira_directo_fallback"] = jira
        if jira.get("ok"):
            resultado["ok"] = True
            resultado["mensaje"] += (
                f" Ticket demo: {jira.get('issue_key')} (API Jira directa)."
            )
    return resultado


async def disparar_visita_registrada(
    visitante: str,
    empresa: str,
    risk_card: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    if TRIGGERWARE_MODE == "polling":
        return {"ok": True, "motivo": "modo_polling_sin_evento_visita"}
    return await disparar_evento(
        "security.visit_registered",
        visitante=visitante,
        empresa=empresa,
        risk_card=risk_card,
        **kwargs,
    )
