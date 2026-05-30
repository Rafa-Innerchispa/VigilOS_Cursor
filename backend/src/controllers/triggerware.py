"""Prueba y documentación TriggerWare (hackathon workflows)."""

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from services import automation_service

router = APIRouter(tags=["triggerware"])


class TriggerWareProbarRequest(BaseModel):
    empresa: str = Field(..., min_length=2)
    visitante: str = Field(default="Visitante prueba")
    nivel: str = Field(default="ALTO", description="BAJO | MEDIO | ALTO")
    evento: str = Field(
        default="security.high_risk_detected",
        description="Nombre del evento que VigilOS envía a TriggerWare",
    )
    conector_sugerido: str = Field(
        default="bizfile_search",
        description="Conector del catálogo TriggerWare (se usa en regla del panel, no vía API directa)",
    )
    cedula: str | None = None
    placa: str | None = None


@router.get("/triggerware/info")
async def triggerware_info():
    return await automation_service.info_triggerware()


@router.get("/triggerware/security-alerts")
async def triggerware_security_alerts(
    limit: int = 50,
    format: str = Query("array", description="array = lista JSON para custom connector; wrapper = {tabla, filas}"),
):
    """
    Lectura para el custom connector «VigilOS» en TriggerWare.
    TriggerWare (nube) debe usar URL pública (ngrok/Cloudflare), no localhost.
    """
    from services.security_alert_service import listar_alertas_recientes

    filas = listar_alertas_recientes(limit=limit)
    if (format or "array").lower() == "wrapper":
        return {"tabla": "security_alerts", "filas": filas}
    return filas


@router.get("/triggerware/guia-conectar-bd")
async def triggerware_guia_conectar_bd():
    return automation_service.guia_conectar_base_datos()


@router.get("/triggerware/estado")
async def triggerware_estado():
    """Checklist integración (Cloudflare URL, Supabase, poll, custom connector)."""
    verif = (
        await automation_service.verificar_token_triggerware()
        if automation_service.TRIGGERWARE_TOKEN
        else {"ok": False}
    )
    return {
        **automation_service.estado_integracion_triggerware(),
        "triggerware_api": verif,
    }


@router.get("/triggerware/verificar-token")
async def triggerware_verificar_token():
    return await automation_service.verificar_token_triggerware()


class GuardarReporteJiraRequest(BaseModel):
    visitante: str = Field(..., min_length=2)
    empresa: str = Field(..., min_length=2)
    reporte: str = Field(..., min_length=5)
    score: int | None = None
    nivel: str | None = None
    decision: str | None = None
    cedula: str | None = None
    placa: str | None = None
    visita_id: str | None = None


@router.post("/triggerware/guardar-reporte-jira")
async def guardar_reporte_jira(body: GuardarReporteJiraRequest):
    """VigilOS → TriggerWare (jira.create_issue) → conector jira_issues en el panel."""
    return await automation_service.guardar_reporte_en_jira(
        visitante=body.visitante,
        empresa=body.empresa,
        reporte=body.reporte,
        score=body.score,
        nivel=body.nivel,
        decision=body.decision,
        cedula=body.cedula,
        placa=body.placa,
        visita_id=body.visita_id,
    )


@router.post("/triggerware/poll")
async def triggerware_poll(trigger_name: str | None = Query(None)):
    """POST /triggers/{name}/poll — consume deltas (docs.triggerware.com/triggers)."""
    return await automation_service.procesar_deltas_y_jira(trigger_name)


class CrearTriggerRequest(BaseModel):
    name: str = Field(
        default="alertas_criticas_vigilos",
        description="Nombre del trigger en TriggerWare",
    )
    query: str = Field(
        default=(
            "Get the latest rows from the security_alerts table where nivel_riesgo is "
            "ALTO or MEDIO, including id, visitante, empresa, and justificacion, "
            "ordered by created_at descending, limit 50"
        ),
        description="Descripción en inglés (NO SQL crudo). El LLM de TriggerWare genera el SELECT.",
    )
    schedule: int = Field(
        default=300,
        ge=30,
        description="Intervalo en segundos (300 = cada 5 min)",
    )


@router.post("/triggerware/crear-trigger-ejemplo")
async def triggerware_crear_trigger(body: CrearTriggerRequest | None = None):
    """
    Crea trigger en TriggerWare (inglés → SQL automático).
    Body JSON opcional: name, query (inglés), schedule.
    """
    import os

    req = body or CrearTriggerRequest()
    public_url = os.getenv("VIGILOS_PUBLIC_URL", "").strip().rstrip("/")

    default_q = (
        "Get the latest rows from the security_alerts table where nivel_riesgo is "
        "ALTO or MEDIO, including id, visitante, empresa, and justificacion, "
        "ordered by created_at descending, limit 50"
    )
    query_text = req.query
    if public_url and (not query_text or query_text.strip() == default_q):
        query_text = f"Fetch data using Vigios connector from base_url {public_url}"
    elif not query_text:
        query_text = default_q

    schedule_val = req.schedule
    if schedule_val == 300:
        schedule_val = 60

    return await automation_service.crear_trigger_ejemplo(
        name=req.name,
        schedule=schedule_val,
        query_english=query_text,
    )


@router.post("/triggerware/probar")
async def triggerware_probar(body: TriggerWareProbarRequest):
    """
    Inserta fila de prueba en security_alerts y ejecuta poll de deltas.
    Jira: conector jira_issues en panel TriggerWare.
    """
    return await automation_service.probar_evento_demo(
        empresa=body.empresa,
        visitante=body.visitante,
        nivel=body.nivel,
        evento=body.evento,
        conector_sugerido=body.conector_sugerido,
        cedula=body.cedula,
        placa=body.placa,
    )
