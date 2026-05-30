import asyncio

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from services import bright_data, gemini
from services.aiml_client import MODEL_GEMINI, intelligence_via_aiml
from services.intelligence_ctx import gateway_label

router = APIRouter(tags=["vision"])


class VisionRequest(BaseModel):
    foto_cedula: str | None = None
    foto_rostro: str | None = None
    cedula: str | None = None
    empresa_proveedor: str | None = None


def _safe(item: object) -> dict:
    if isinstance(item, Exception):
        return {"error": str(item)}
    return item if isinstance(item, dict) else {"raw": item}


def _es_respuesta_simulada(raw: str | None) -> bool:
    if not raw:
        return True
    low = str(raw).lower()
    return (
        "simulado" in low
        or "fallback" in low
        or "visitante demo" in low
        or '"cedula": "0000000000"' in low
    )


def _serp_flags_para_ui(serp_flags_raw: dict) -> list[str]:
    """Solo alertas reales (keywords negativas), no metadatos numéricos."""
    if not serp_flags_raw.get("alertas_detectadas"):
        return []
    keywords = serp_flags_raw.get("keywords") or []
    if isinstance(keywords, list) and keywords:
        return [f"web:{k}" for k in keywords]
    return ["web:alerta_generica"]


@router.post("/analizar")
async def analizar_vision(body: VisionRequest):
    if not body.foto_rostro or not body.foto_cedula:
        raise HTTPException(
            status_code=400,
            detail="Capture rostro y documento antes de analizar.",
        )

    tasks = [
        gemini.ocr_cedula(body.foto_cedula),
        gemini.match_facial(body.foto_cedula, body.foto_rostro),
        gemini.analizar_riesgo_visual(body.foto_rostro),
    ]
    if body.cedula:
        tasks.append(bright_data.consultar_serp(body.empresa_proveedor or "Visitante", body.cedula))
    else:
        tasks.append(asyncio.sleep(0, result={}))

    ocr_result, match_result, visual_result, serp_result = await asyncio.gather(
        *tasks, return_exceptions=True
    )

    ocr = _safe(ocr_result)
    match = _safe(match_result)
    visual = _safe(visual_result)
    serp = _safe(serp_result)
    parsed_match = match.get("parsed") or {}
    parsed_visual = visual.get("parsed") or {}
    serp_flags_raw = bright_data.detectar_flags_serp(serp) if isinstance(serp, dict) else {}
    flags_osint = (
        _serp_flags_para_ui(serp_flags_raw) if isinstance(serp_flags_raw, dict) else []
    )

    mismo = parsed_match.get("mismo_individuo")
    confianza = int(parsed_match.get("confianza", 0) or 0)
    alerta_visual = bool(parsed_visual.get("alerta_visual", False))

    if mismo is False or confianza < 55:
        veredicto = "revision"
        resumen = "Las fotos no coinciden claramente o la confianza es baja."
    elif alerta_visual or flags_osint:
        veredicto = "revision"
        resumen = "Coincidencia facial aceptable, pero hay señales de riesgo visual u OSINT."
    else:
        veredicto = "acceso"
        resumen = "Rostro coincide con el documento; sin alertas críticas detectadas."

    via_aiml = intelligence_via_aiml()
    match_raw = match.get("raw") if isinstance(match, dict) else ""
    ocr_raw = ocr.get("raw") if isinstance(ocr, dict) else ""
    visual_raw = visual.get("raw") if isinstance(visual, dict) else ""

    return {
        "veredicto": veredicto,
        "resumen": resumen,
        "gateway_inteligencia": gateway_label(via_aiml),
        "fuentes": {
            "ocr": ocr.get("fuente") if isinstance(ocr, dict) else None,
            "match_facial": match.get("fuente") if isinstance(match, dict) else None,
            "analisis_visual": visual.get("fuente") if isinstance(visual, dict) else None,
            "serp": serp.get("fuente") if isinstance(serp, dict) else "bright_data_serp",
        },
        "verificacion": {
            "modelo_vision": MODEL_GEMINI if via_aiml else "gemini-2.5-flash (Google directo)",
            "proveedor": "api.aimlapi.com" if via_aiml else "generativelanguage.googleapis.com",
            "match_llm_real": not _es_respuesta_simulada(match_raw),
            "ocr_llm_real": not _es_respuesta_simulada(ocr_raw),
            "visual_llm_real": not _es_respuesta_simulada(visual_raw),
            "osint_motor": "Bright Data SERP (búsqueda web por keywords, no es Gemini)",
            "osint_resultados_google": serp_flags_raw.get("resultados_aproximados", 0)
            if isinstance(serp_flags_raw, dict)
            else 0,
            "como_validar": (
                "Si match_llm_real=false, no hubo Gemini/AIML (fallback local). "
                "Revise detalle.match.raw en la respuesta JSON o logs del backend."
            ),
        },
        "datos_extraidos": ocr.get("parsed", {}),
        "match_facial": {
            "mismo_individuo": mismo,
            "confianza": confianza,
            "observaciones": parsed_match.get("observaciones"),
        },
        "analisis_visual": parsed_visual,
        "serp_flags": flags_osint,
        "detalle": {"ocr": ocr, "match": match, "visual": visual, "serp": serp},
    }


class VerificarPlacaRequest(BaseModel):
    foto_placa: str
    placa_registrada: str
    color_registrado: str | None = None


@router.post("/verificar-placa")
async def verificar_placa_salida(body: VerificarPlacaRequest):
    ocr = _safe(await gemini.ocr_cedula(body.foto_placa))
    visual = _safe(await gemini.analizar_snapshot_riesgo(body.foto_placa))
    parsed_ocr = ocr.get("parsed") or {}
    placa_detectada = (
        parsed_ocr.get("placa")
        or parsed_ocr.get("numero_placa")
        or parsed_ocr.get("documento")
        or ""
    )
    if isinstance(placa_detectada, str):
        placa_detectada = placa_detectada.upper().replace(" ", "")
    reg = body.placa_registrada.upper().replace("-", "").replace(" ", "")
    coincide_placa = not placa_detectada or reg in placa_detectada or placa_detectada in reg
    parsed_visual = visual.get("parsed") or {}
    observaciones = parsed_visual.get("observaciones") or parsed_ocr.get("observaciones") or ""
    veredicto = "acceso" if coincide_placa else "revision"
    resumen = (
        "Placa coherente con el registro de ingreso."
        if coincide_placa
        else "La placa en foto no coincide claramente con el registro."
    )
    if parsed_visual.get("alerta_visual"):
        veredicto = "revision"
        resumen += " Alerta visual en el vehículo."
    return {
        "veredicto": veredicto,
        "resumen": resumen,
        "placa_detectada": placa_detectada or None,
        "coincide_placa": coincide_placa,
        "color_registrado": body.color_registrado,
        "observaciones": observaciones,
        "analisis_visual": parsed_visual,
    }
