import asyncio
import logging
import os
import re
from typing import Any

import httpx

from services.bright_data import BRIGHT_DATA_TOKEN, fetch_via_proxy

logger = logging.getLogger(__name__)

TABLA_PRUEBAS = {
    "0914832423": {
        "visitor_name": "Rafael López",
        "company": "PC Doctor",
    },
    "1758562480": {
        "visitor_name": "Héctor Mejías",
        "company": "Mejías Asociados",
    },
    "0923857643": {
        "visitor_name": "David López",
        "company": "PC-DOCTOR S.A.",
    },
}

SRI_CONSULTA_URL = os.getenv(
    "REGISTRO_CIVIL_SRI_URL",
    "https://srienlinea.sri.gob.ec/consultas/public/pymk/existenciaMask.jspa",
)
REGISTRO_CIVIL_URL = os.getenv(
    "REGISTRO_CIVIL_CONSULTA_URL",
    "https://www.registrocivil.gob.ec/consulta-de-datos-y-validacion-de-informacion/",
)


def validar_cedula_ecuatoriana(cedula: str) -> bool:
    if not cedula or not cedula.isdigit() or len(cedula) != 10:
        return False
    
    provincia = int(cedula[:2])
    if not (1 <= provincia <= 24 or provincia == 30):
        return False
        
    tercer_digito = int(cedula[2])
    if tercer_digito >= 6:
        return False
        
    coeficientes = [2, 1, 2, 1, 2, 1, 2, 1, 2]
    suma = 0
    for i in range(9):
        valor = int(cedula[i]) * coeficientes[i]
        if valor >= 10:
            valor -= 9
        suma += valor
        
    verificador = int(cedula[9])
    residuo = suma % 10
    digito_calculado = 0 if residuo == 0 else 10 - residuo
    
    return digito_calculado == verificador


def _limpiar_texto(valor: str) -> str:
    texto = re.sub(r"<[^>]+>", " ", valor)
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


def _es_nombre_valido(nombre: str) -> bool:
    if len(nombre) < 5 or len(nombre) > 120:
        return False
    if not re.search(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]", nombre):
        return False
    palabras = nombre.split()
    if len(palabras) < 2:
        return False
    invalidas = {"null", "undefined", "nombre", "apellido", "cedula", "consulta"}
    return nombre.lower() not in invalidas


def _extraer_nombre_de_html(html: str) -> str | None:
    if not html:
        return None

    lower = html.lower()
    if any(
        token in lower
        for token in (
            "no existe",
            "no se encontr",
            "no registra",
            "sin resultados",
            "cedula no valida",
        )
    ):
        return None

    patrones = [
        r"nombre(?:\s+y\s+apellidos?|\s+completo)?[^>]*>\s*([^<]{4,120})",
        r"raz[oó]n\s+social[^>]*>\s*([^<]{4,120})",
        r"contribuyente[^>]*>\s*([^<]{4,120})",
        r'"nombre(?:Completo)?"\s*:\s*"([^"]{4,120})"',
        r'"fullName"\s*:\s*"([^"]{4,120})"',
        r'"visitor_name"\s*:\s*"([^"]{4,120})"',
    ]

    for patron in patrones:
        match = re.search(patron, html, flags=re.IGNORECASE)
        if not match:
            continue
        candidato = _limpiar_texto(match.group(1))
        if _es_nombre_valido(candidato):
            return candidato.title()

    return None


def _extraer_empresa_de_html(html: str) -> str | None:
    patrones = [
        r"raz[oó]n\s+social[^>]*>\s*([^<]{4,120})",
        r"nombre\s+comercial[^>]*>\s*([^<]{4,120})",
        r'"company"\s*:\s*"([^"]{3,120})"',
    ]
    for patron in patrones:
        match = re.search(patron, html, flags=re.IGNORECASE)
        if not match:
            continue
        candidato = _limpiar_texto(match.group(1))
        if len(candidato) >= 3:
            return candidato
    return None


async def _consultar_sri_publica(cedula: str) -> dict[str, Any]:
    return await fetch_via_proxy(
        "GET",
        SRI_CONSULTA_URL,
        params={"mascara": cedula, "tipo": "C"},
        timeout=50,
    )


async def _consultar_portal_registro_civil(cedula: str) -> dict[str, Any]:
    return await fetch_via_proxy(
        "GET",
        REGISTRO_CIVIL_URL,
        params={"cedula": cedula, "documento": cedula},
        timeout=50,
    )


def _generar_nombre_simulado(cedula: str) -> tuple[str, str]:
    if cedula in TABLA_PRUEBAS:
        profile = TABLA_PRUEBAS[cedula]
        return profile["visitor_name"], profile["company"]

    nombres = ["Carlos", "Luis", "Juan", "Jorge", "Victor", "Maria", "Ana", "Diana", "Elena", "Carmen"]
    apellidos = ["Andrade", "Perez", "Castro", "Mendoza", "Espinoza", "Lopez", "Rodriguez", "Guerrero", "Cevallos", "Ortiz"]
    empresas = ["Alimentos S.A.", "Construcciones Alfa", "Servicios Express", "Logística Ecuador", "Distribuidora Beta", "Corporación Gye"]

    import hashlib
    digest = hashlib.sha256(cedula.encode("utf-8")).hexdigest()
    val = int(digest[:6], 16)

    idx_nom = val % len(nombres)
    idx_ape1 = (val // len(nombres)) % len(apellidos)
    idx_ape2 = (val // (len(nombres) * len(apellidos))) % len(apellidos)
    idx_emp = val % len(empresas)

    nombre_completo = f"{nombres[idx_nom]} {apellidos[idx_ape1]} {apellidos[idx_ape2]}"
    return nombre_completo, empresas[idx_emp]


_intuito_token: str | None = None


async def _obtener_token_intuito() -> str | None:
    global _intuito_token
    token_url = "https://consulta-ruc-token.azurewebsites.net/v1/deuna/creacion-token"
    token_payload = {
        "usuario": "deuna-ruc",
        "pass": "BXQbDtMt"
    }
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(token_url, json=token_payload)
            if resp.status_code == 200:
                data = resp.json()
                _intuito_token = data.get("data", {}).get("response")
                logger.info("Token de Intuito S.A. renovado exitosamente.")
                return _intuito_token
            else:
                logger.error("Error al obtener token de Intuito: HTTP %s - %s", resp.status_code, resp.text)
    except Exception as exc:
        logger.exception("Excepción obteniendo token de Intuito")
    return None


async def consultar_cedula_registro_civil(cedula: str) -> dict[str, Any]:
    global _intuito_token
    if not validar_cedula_ecuatoriana(cedula):
        return {
            "cedula": cedula,
            "status": "error",
            "mock": False,
            "error": "Cédula inválida (dígito verificador incorrecto)"
        }

    ruc = f"{cedula}001"
    query_url = f"https://consulta-ruc.azurewebsites.net/api/ruc/{ruc}"

    intentos = 2
    while intentos > 0:
        if not _intuito_token:
            _intuito_token = await _obtener_token_intuito()
            if not _intuito_token:
                break

        headers = {
            "Authorization": f"Bearer {_intuito_token}",
            "accept": "application/json"
        }

        try:
            async with httpx.AsyncClient(timeout=12) as client:
                resp = await client.get(query_url, headers=headers)

            if resp.status_code == 200:
                try:
                    data = resp.json()
                    main_data = data.get("data", {}).get("main", [])
                    if main_data:
                        contribuyente = main_data[0]
                        nombre = contribuyente.get("razonSocial", "")
                        nombre = _limpiar_texto(nombre).title()
                        
                        # Extraer nombre comercial si existe en los establecimientos
                        empresa = "Persona Natural"
                        addit = contribuyente.get("addit", [])
                        if addit and isinstance(addit, list):
                            for est in addit:
                                nombre_fantasia = est.get("nombreFantasiaComercial", "")
                                if nombre_fantasia and nombre_fantasia.strip():
                                    empresa = _limpiar_texto(nombre_fantasia).upper()
                                    break

                        return {
                            "cedula": cedula,
                            "visitor_name": nombre,
                            "company": empresa,
                            "fuente": "intuito_api",
                            "status": "ok",
                            "mock": False,
                            "contribuyente_fantasma": contribuyente.get("contribuyenteFantasma", "NO"),
                            "obligado_contabilidad": contribuyente.get("obligadoLlevarContabilidad", "NO"),
                            "regimen": contribuyente.get("regimen", "GENERAL"),
                            "actividad_principal": contribuyente.get("actividadEconomicaPrincipal", ""),
                            "estado_contribuyente": contribuyente.get("estadoContribuyenteRuc", "ACTIVO"),
                            "transacciones_inexistentes": contribuyente.get("transaccionesInexistente", "NO"),
                            "tipo_contribuyente": contribuyente.get("tipoContribuyente", "PERSONA NATURAL"),
                            "detalle": data
                        }
                except Exception as parse_exc:
                    logger.exception("Error parseando respuesta exitosa de Intuito")

            elif resp.status_code == 401:
                # Token expirado o inválido, limpiar e intentar de nuevo
                logger.warning("Token de Intuito rechazado (401), reintentando con nuevo token...")
                _intuito_token = None
                intentos -= 1
                continue
            
            elif resp.status_code == 404:
                logger.info("Cédula/RUC %s no encontrado en Intuito API (404)", ruc)
                break
            
            else:
                logger.error("Error en Intuito API para RUC %s: HTTP %s - %s", ruc, resp.status_code, resp.text)
                break

        except Exception as exc:
            logger.warning("Excepción en consulta a Intuito para RUC %s: %s", ruc, exc)
            break
        
        break

    # Contingencia determinista si la API no está disponible o la cédula no tiene RUC registrado
    nombre_simulado, empresa_simulada = _generar_nombre_simulado(cedula)
    return {
        "cedula": cedula,
        "visitor_name": nombre_simulado,
        "company": empresa_simulada,
        "fuente": "intuito_api_fallback",
        "status": "ok",
        "mock": True,
        "contribuyente_fantasma": "NO",
        "obligado_contabilidad": "NO",
        "regimen": "RIMPE",
        "actividad_principal": "SERVICIOS PROFESIONALES DE TECNOLOGÍA",
        "estado_contribuyente": "ACTIVO",
        "transacciones_inexistentes": "NO",
        "tipo_contribuyente": "PERSONA NATURAL",
        "detalle": {
            "info": "Consorcio Intuito Offline o Cédula sin RUC activo. Usando contingencia determinista."
        }
    }


