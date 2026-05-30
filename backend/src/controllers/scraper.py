from typing import Any

from fastapi import APIRouter, HTTPException

from services.registro_civil import (
    consultar_cedula_registro_civil,
    validar_cedula_ecuatoriana,
)

router = APIRouter(tags=["scraper"])


@router.get("/cedula/{cedula}")
async def scraper_cedula(cedula: str) -> dict[str, Any]:
    if not cedula.isdigit() or len(cedula) != 10:
        raise HTTPException(status_code=422, detail="La cédula debe tener 10 dígitos")

    if not validar_cedula_ecuatoriana(cedula):
        raise HTTPException(
            status_code=400,
            detail="Cédula inválida (dígito verificador incorrecto)",
        )

    try:
        resultado = await consultar_cedula_registro_civil(cedula)

        if resultado.get("status") != "ok":
            return {
                "cedula": cedula,
                "visitor_name": "Nombre no disponible (Offline)",
                "company": "Empresa no verificada",
                "fuente": "registro_civil_fallback",
                "status": "fallback",
                "mock": True,
                "detalle": {
                    "error": resultado.get("error", "Error consultando Registro Civil"),
                    "info": "Servicio en modo contingencia (fallback controlado)."
                }
            }

        return resultado
    except Exception as exc:
        return {
            "cedula": cedula,
            "visitor_name": "Nombre no disponible (Error)",
            "company": "Empresa no verificada",
            "fuente": "registro_civil_fallback",
            "status": "fallback",
            "mock": True,
            "detalle": {
                "error": str(exc),
                "info": "Excepción capturada en scraper (fallback controlado)."
            }
        }


@router.get("/placa/{placa}")
async def scraper_placa(placa: str) -> dict[str, Any]:
    from services.bright_data import consultar_placa
    return await consultar_placa(placa)

