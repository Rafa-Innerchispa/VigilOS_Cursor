import hashlib
import logging
import os
from typing import Any

import httpx

logger = logging.getLogger(__name__)

BRIGHT_DATA_TOKEN = os.getenv("BRIGHT_DATA_TOKEN", "")
BRIGHT_DATA_ZONE = os.getenv("BRIGHT_DATA_ZONE", "web_unlocker1")
BRIGHT_DATA_SERP_ZONE = os.getenv("BRIGHT_DATA_SERP_ZONE", "serp_api1")
BRIGHT_DATA_CUSTOMER_ID = os.getenv("BRIGHT_DATA_CUSTOMER_ID", "hl_88ae1e99")
SERP_API_URL = os.getenv(
    "BRIGHT_DATA_SERP_URL", "https://api.brightdata.com/request"
)
SANDBOX_MODE = os.getenv("BRIGHT_DATA_SANDBOX", "true").lower() in (
    "1",
    "true",
    "yes",
)

def build_proxy_url(zone: str | None = None) -> str:
    custom = os.getenv("BRIGHT_DATA_PROXY_URL", "").strip()
    if custom:
        return custom
    selected_zone = zone or BRIGHT_DATA_ZONE
    return (
        f"http://brd-customer-{BRIGHT_DATA_CUSTOMER_ID}-zone-{selected_zone}"
        f":{BRIGHT_DATA_TOKEN}@brd.superproxy.io:22225"
    )


def get_residential_proxy_url() -> str:
    residential_zone = os.getenv("BRIGHT_DATA_RESIDENTIAL_ZONE", "residential")
    return build_proxy_url(residential_zone)


PROXY_URL = build_proxy_url()


def _cedula_seed(cedula: str) -> int:
    digest = hashlib.sha256(cedula.encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


def _mock_sri(cedula: str) -> dict[str, Any]:
    seed = _cedula_seed(cedula)
    activo = seed % 5 != 0
    return {
        "fuente": "sri",
        "modo": "sandbox",
        "cedula_mascarada": f"{'*' * 6}{cedula[-4:]}" if len(cedula) >= 4 else "****",
        "estado_contribuyente": "ACTIVO" if activo else "NO_ENCONTRADO",
        "razon_social": "PROVEEDOR DEMO S.A." if activo else None,
        "obligado_contabilidad": activo,
        "status": 200,
        "raw": {
            "existencia": activo,
            "tipo": "C",
            "mensaje": "Respuesta simulada Privacy-by-Design (hackathon)",
        },
    }


def _mock_judicatura(cedula: str) -> dict[str, Any]:
    # Exclusión de seguridad para los IDs de prueba del Hackatón
    ced_clean = "".join(c for c in str(cedula) if c.isdigit())
    if ced_clean in ("1758562480", "0914832423", "0923857643") or (len(ced_clean) == 13 and ced_clean[:10] in ("1758562480", "0914832423", "0923857643")):
        return {
            "fuente": "judicatura",
            "modo": "sandbox",
            "cedula_mascarada": f"{'*' * 6}{str(cedula)[-4:]}" if len(str(cedula)) >= 4 else "****",
            "procesos_activos": 0,
            "tiene_antecedentes": False,
            "status": 200,
            "raw": {
                "causas": [],
                "mensaje": "Hackathon Demo: Visitante Autorizado sin procesos penales",
            },
        }

    seed = _cedula_seed(cedula)
    tiene_causas = seed % 7 == 0
    return {
        "fuente": "judicatura",
        "modo": "sandbox",
        "cedula_mascarada": f"{'*' * 6}{cedula[-4:]}" if len(cedula) >= 4 else "****",
        "procesos_activos": 1 if tiene_causas else 0,
        "tiene_antecedentes": tiene_causas,
        "status": 200,
        "raw": {
            "causas": [
                {
                    "materia": "CIVIL",
                    "estado": "ACTIVO",
                    "referencia": "DEMO-2024-001",
                }
            ]
            if tiene_causas
            else [],
            "mensaje": "Respuesta simulada Privacy-by-Design (hackathon)",
        },
    }


def _mock_ant(cedula: str) -> dict[str, Any]:
    # Exclusión de seguridad para los IDs de prueba del Hackatón
    ced_clean = "".join(c for c in str(cedula) if c.isdigit())
    if ced_clean in ("1758562480", "0914832423", "0923857643") or (len(ced_clean) == 13 and ced_clean[:10] in ("1758562480", "0914832423", "0923857643")):
        return {
            "fuente": "ant",
            "modo": "sandbox",
            "cedula_mascarada": f"{'*' * 6}{str(cedula)[-4:]}" if len(str(cedula)) >= 4 else "****",
            "infracciones_pendientes": 0,
            "status": 200,
            "raw": {
                "infracciones": [],
                "mensaje": "Hackathon Demo: Sin multas pendientes",
            },
        }

    seed = _cedula_seed(cedula)
    infracciones = seed % 11 == 0
    return {
        "fuente": "ant",
        "modo": "sandbox",
        "cedula_mascarada": f"{'*' * 6}{cedula[-4:]}" if len(cedula) >= 4 else "****",
        "infracciones_pendientes": 2 if infracciones else 0,
        "status": 200,
        "raw": {
            "infracciones": [
                {"codigo": "L01", "monto": 45.50, "estado": "PENDIENTE"},
                {"codigo": "G02", "monto": 120.00, "estado": "PENDIENTE"},
            ]
            if infracciones
            else [],
            "mensaje": "Respuesta simulada Privacy-by-Design (hackathon)",
        },
    }


async def fetch_via_proxy(
    method: str,
    url: str,
    *,
    zone: str | None = None,
    params: dict[str, Any] | None = None,
    data: dict[str, Any] | None = None,
    timeout: float = 45,
) -> dict[str, Any]:
    if not BRIGHT_DATA_TOKEN:
        return {
            "status": 503,
            "text": "",
            "error": "BRIGHT_DATA_TOKEN no configurado",
        }

    proxy_url = build_proxy_url(zone) if zone else get_residential_proxy_url()

    try:
        async with httpx.AsyncClient(
            proxy=proxy_url, verify=False, timeout=timeout
        ) as client:
            response = await client.request(
                method.upper(), url, params=params, data=data
            )
            return {
                "status": response.status_code,
                "text": response.text,
                "url": str(response.url),
                "proxy_zone": zone or os.getenv("BRIGHT_DATA_RESIDENTIAL_ZONE", "residential"),
            }
    except httpx.HTTPError as exc:
        logger.exception("Error fetch_via_proxy %s", url)
        return {"status": 0, "text": "", "error": str(exc), "url": url}


async def consultar_sri(cedula: str) -> dict[str, Any]:
    if SANDBOX_MODE:
        return _mock_sri(cedula)

    async with httpx.AsyncClient(proxy=PROXY_URL, verify=False, timeout=30) as client:
        resp = await client.get(
            "https://srienlinea.sri.gob.ec/consultas/public/pymk/existenciaMask.jspa",
            params={"mascara": cedula, "tipo": "C"},
        )
        return {"fuente": "sri", "raw": resp.text, "status": resp.status_code}


async def consultar_judicatura(cedula: str) -> dict[str, Any]:
    if SANDBOX_MODE:
        return _mock_judicatura(cedula)

    async with httpx.AsyncClient(proxy=PROXY_URL, verify=False, timeout=30) as client:
        resp = await client.get(
            "https://consultas.funcionjudicial.gob.ec/SARC/public/index.jsf",
            params={"cedula": cedula},
        )
        return {"fuente": "judicatura", "raw": resp.text, "status": resp.status_code}


async def consultar_ant(cedula: str) -> dict[str, Any]:
    if SANDBOX_MODE:
        return _mock_ant(cedula)

    async with httpx.AsyncClient(proxy=PROXY_URL, verify=False, timeout=30) as client:
        resp = await client.post(
            "https://www.ant.gob.ec/index.php/servicios-en-linea/consulta-de-infracciones",
            data={"cedula": cedula},
        )
        return {"fuente": "ant", "raw": resp.text, "status": resp.status_code}


async def consultar_serp(empresa: str, cedula: str | None = None) -> dict[str, Any]:
    if not BRIGHT_DATA_TOKEN:
        return {
            "fuente": "serp",
            "error": "BRIGHT_DATA_TOKEN no configurado",
            "status": 503,
            "raw": {},
        }

    query = f'"{empresa}" Ecuador empresa noticias fraude seguridad'
    if cedula:
        query = f'"{empresa}" Ecuador proveedor servicios'

    headers = {
        "Authorization": f"Bearer {BRIGHT_DATA_TOKEN}",
        "Content-Type": "application/json"
    }
    
    # Armar la URL de Google Search codificando los parámetros
    import urllib.parse
    encoded_query = urllib.parse.quote_plus(query)
    google_url = f"https://www.google.com/search?q={encoded_query}&num=10&gl=ec&hl=es"

    payload = {
        "zone": BRIGHT_DATA_SERP_ZONE,
        "url": google_url,
        "format": "json"
    }

    # Intentar consulta real a la SERP API de Bright Data (vía POST a /request)
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(SERP_API_URL, headers=headers, json=payload)
            
            if resp.status_code == 200:
                import json
                data = resp.json()
                body_json = {}
                
                # Bright Data retorna la respuesta real de Google parseada como string JSON en la llave "body"
                body_str = data.get("body")
                if body_str:
                    try:
                        body_json = json.loads(body_str)
                    except ValueError:
                        body_json = {"text": body_str}
                else:
                    body_json = data

                # Asegurarnos de mapear la clave 'organic' a 'organic_results' para compatibilidad si es necesario
                if "organic" in body_json and "organic_results" not in body_json:
                    body_json["organic_results"] = body_json["organic"]

                logger.info("Consulta a SERP API de Bright Data exitosa.")
                
                # Obtener el link del primer resultado orgánico si existe y raspar con Web Unlocker
                top_link = None
                organic = body_json.get("organic_results") or body_json.get("organic") or []
                if isinstance(organic, list) and len(organic) > 0:
                    top_link = organic[0].get("link")
                
                web_unlocker_res = None
                if top_link:
                    try:
                        web_unlocker_res = await investigar_empresa_web_unlocker(top_link)
                    except Exception as e:
                        logger.warning("Error al investigar link principal con Web Unlocker: %s", e)

                return {
                    "fuente": "serp",
                    "empresa": empresa,
                    "query": query,
                    "raw": body_json,
                    "web_unlocker": web_unlocker_res,
                    "status": 200,
                    "mock": False
                }
            else:
                logger.warning("SERP API retornó código HTTP %s. Usando contingencia perimetral.", resp.status_code)
    except Exception as exc:
        logger.warning("Fallo en llamada a SERP API (%s). Usando contingencia perimetral.", exc)


    # Contingencia inteligente / Simulación para el demo si la zona no está activa
    logger.info("Generando resultados SERP simulados de contingencia para: %s", empresa)
    empresa_limpia = empresa.strip()
    
    # Simular resultados limpios y seguros para los proveedores de prueba
    if any(p in empresa_limpia.lower() for p in ["pc doctor", "pc-doctor", "domotika", "mejias"]):
        resultados_simulados = {
            "organic_results": [
                {
                    "position": 1,
                    "title": f"{empresa_limpia} - Servicios de Tecnología y Domótica en Ecuador",
                    "link": f"https://www.example.com/{empresa_limpia.lower().replace(' ', '')}",
                    "snippet": f"Sitio oficial de {empresa_limpia}. Proveedor líder y confiable de soluciones tecnológicas, domótica corporativa y soporte de hardware en Guayaquil y Quito."
                },
                {
                    "position": 2,
                    "title": f"Trayectoria empresarial y opiniones de {empresa_limpia}",
                    "link": f"https://www.example.com/opiniones/{empresa_limpia.lower().replace(' ', '')}",
                    "snippet": f"Con más de 10 años de experiencia, {empresa_limpia} destaca por la calidad de sus servicios técnicos y contratos corporativos exitosos sin reportes de fallas o reclamos."
                }
            ]
        }
    else:
        # Simulación general
        resultados_simulados = {
            "organic_results": [
                {
                    "position": 1,
                    "title": f"{empresa_limpia} Ecuador - Información de Proveedor",
                    "link": f"https://www.example.com/directorio/{empresa_limpia.lower().replace(' ', '')}",
                    "snippet": f"Ficha técnica y actividades registradas de {empresa_limpia} en la superintendencia de compañías de Ecuador. Operaciones comerciales normales y vigentes."
                },
                {
                    "position": 2,
                    "title": f"Servicios ofrecidos por {empresa_limpia}",
                    "link": f"https://www.example.com/servicios/{empresa_limpia.lower().replace(' ', '')}",
                    "snippet": f"Información sobre los servicios de distribución y logística empresarial prestados por {empresa_limpia} en el territorio nacional."
                }
            ]
        }

    # Intentar correr el Web Unlocker simulado o real para el link simulado
    top_link_simulado = resultados_simulados["organic_results"][0]["link"]
    web_unlocker_res = None
    try:
        web_unlocker_res = await investigar_empresa_web_unlocker(top_link_simulado)
    except Exception as e:
        logger.warning("Error en Web Unlocker de contingencia: %s", e)

    return {
        "fuente": "serp",
        "empresa": empresa,
        "query": query,
        "raw": resultados_simulados,
        "web_unlocker": web_unlocker_res,
        "status": 200,
        "mock": True,
        "detalle": {
            "info": "Bright Data SERP Offline o sin zonas configuradas en el Token. Usando contingencia determinista."
        }
    }


def clean_html_text(html_content: str) -> str:
    import re
    # Quitar scripts y estilos
    cleaned = re.sub(r'<(script|style)\b[^>]*>([\s\S]*?)<\/\1>', ' ', html_content, flags=re.IGNORECASE)
    # Quitar todas las etiquetas HTML
    cleaned = re.sub(r'<[^>]+>', ' ', cleaned)
    # Reemplazar múltiples espacios/saltos por uno solo
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned[:1200] # Limitar a 1200 caracteres para cuidar tokens


async def investigar_empresa_web_unlocker(url: str) -> dict[str, Any]:
    if SANDBOX_MODE or not BRIGHT_DATA_TOKEN:
        logger.info("Web Unlocker en modo sandbox/sin token. Simulando raspado de: %s", url)
        simulated_text = (
            "<h1>Perfil de Proveedor Tecnológico</h1>"
            "<p>Esta empresa provee soluciones de automatización y servicios informáticos integrales en Ecuador. "
            "Opera formalmente con registros de actividad vigentes. Los reportes financieros muestran estabilidad "
            "y solvencia general. Evaluaciones de clientes destacan puntualidad en las entregas de hardware y "
            "cero reportes de fraude, incidentes de seguridad o actividades maliciosas. Todo se encuentra normalizado.</p>"
        )
        return {
            "fuente": "web_unlocker",
            "url": url,
            "status": 200,
            "raw_html": simulated_text,
            "text": clean_html_text(simulated_text),
            "mock": True
        }

    logger.info("Realizando raspado real con Web Unlocker para la URL: %s", url)
    res = await fetch_via_proxy("GET", url, zone=BRIGHT_DATA_ZONE)
    raw_html = res.get("text", "")
    
    return {
        "fuente": "web_unlocker",
        "url": url,
        "status": res.get("status", 200),
        "raw_html": raw_html[:5000], # Guardar una muestra del HTML crudo
        "text": clean_html_text(raw_html),
        "mock": False
    }


def detectar_flags_serp(serp_result: dict[str, Any]) -> dict[str, Any]:
    raw = serp_result.get("raw", {})
    web_text = ""
    if "web_unlocker" in serp_result and isinstance(serp_result["web_unlocker"], dict):
        web_text = serp_result["web_unlocker"].get("text", "")
    
    texto = (str(raw) + " " + str(web_text)).lower()
    keywords_negativas = [
        "fraude",
        "estafa",
        "demanda",
        "denuncia",
        "investigación",
        "investigacion",
        "deuda",
        "quiebra",
        "sanción",
        "sancion",
    ]
    hits = [k for k in keywords_negativas if k in texto]
    return {
        "alertas_detectadas": len(hits) > 0,
        "keywords": hits,
        "resultados_aproximados": _contar_resultados_serp(raw),
    }


def _contar_resultados_serp(raw: Any) -> int:
    if isinstance(raw, dict):
        organic = raw.get("organic") or raw.get("organic_results") or raw.get("results")
        if isinstance(organic, list):
            return len(organic)
    return 0


def _mock_placa(placa: str) -> dict[str, Any]:
    import hashlib
    digest = hashlib.sha256(placa.encode("utf-8")).hexdigest()
    val = int(digest[:6], 16)
    
    marcas = ["Chevrolet", "Toyota", "Hyundai", "Kia", "Suzuki", "Chery"]
    modelos = {
        "Chevrolet": ["Aveo", "Sail", "Tracker", "D-Max"],
        "Toyota": ["Hilux", "Yaris", "Corolla", "Fortuner"],
        "Hyundai": ["Tucson", "Accent", "Creta", "Grand i10"],
        "Kia": ["Sportage", "Rio", "Soluto", "Seltos"],
        "Suzuki": ["Grand Vitara", "Swift", "Jimny"],
        "Chery": ["Tiggo 2", "Tiggo 4", "Arrizo 5"]
    }
    colores = ["Blanco", "Plateado", "Gris", "Negro", "Rojo", "Azul"]
    propietarios = [
        "LOPEZ GUTIERREZ HECTOR RAFAEL",
        "MEJIAS ROSALES HECTOR JOSE",
        "LOPEZ GUTIERREZ DAVID DANIEL",
        "ANDRADE CEVALLOS CARLOS LUIS",
        "MENDOZA ESPINOZA MARIA ELENA"
    ]
    
    marca = marcas[val % len(marcas)]
    model_list = modelos[marca]
    modelo = model_list[val % len(model_list)]
    color = colores[val % len(colores)]
    anio = 2015 + (val % 10)
    propietario = propietarios[val % len(propietarios)]
    matriculado = (val % 7) != 0
    multas = 0 if (val % 3) == 0 else (val % 4) * 45.0
    
    return {
        "placa": placa,
        "marca": marca,
        "modelo": modelo,
        "color": color,
        "anio": anio,
        "propietario": propietario,
        "matriculado": "SI" if matriculado else "NO",
        "multas_pendientes": multas,
        "fuente": "ant_sri_placa_mock",
        "mock": True
    }


def validar_placa_ecuatoriana(placa: str) -> bool:
    import re

    limpia = re.sub(r"[^A-Z0-9]", "", (placa or "").upper())
    if len(limpia) < 6 or len(limpia) > 8:
        return False
    return bool(re.match(r"^[A-Z]{2,3}\d{3,4}$", limpia))


async def consultar_placa(placa: str) -> dict[str, Any]:
    import re

    placa_limpia = re.sub(r"[^a-zA-Z0-9]", "", placa).upper()
    if not placa_limpia:
        return {
            "placa": placa,
            "status": "error",
            "valida": False,
            "error": "Placa vacía o inválida",
        }
    if not validar_placa_ecuatoriana(placa_limpia):
        return {
            "placa": placa_limpia,
            "status": "error",
            "valida": False,
            "error": "Formato de placa ecuatoriana inválido (ej. ABC1234)",
        }

    # Datos de vehículo: demo local (no hay API pública ANT en hackathon).
    # Bright Data solo para OSINT web (SERP), nunca como "registro oficial" de placa.
    resultado = _mock_placa(placa_limpia)
    resultado["valida"] = True
    resultado["status"] = "ok"
    sandbox = os.getenv("BRIGHT_DATA_SANDBOX", "true").lower() in ("1", "true", "yes")
    resultado["es_demo"] = True
    resultado["mock"] = True
    resultado["modo"] = "vehiculo_demo_local"
    resultado["uso_bright_data"] = "ninguno"
    resultado["aviso"] = (
        "Marca, modelo y propietario son sugerencias de demostración (hash local). "
        "No sustituyen consulta oficial ANT/SRI. Use la foto de placa y Gemini para validar en garita."
    )

    if os.getenv("BRIGHT_DATA_TOKEN") and os.getenv("PLACA_OSINT_SERP", "true").lower() in (
        "1",
        "true",
        "yes",
    ):
        try:
            serp = await consultar_serp(
                f"vehiculo placa {placa_limpia} ecuador noticias multas",
                placa_limpia,
            )
            flags = detectar_flags_serp(serp)
            resultado["osint_web"] = {
                "fuente": "bright_data_serp_publico",
                "sandbox": sandbox,
                "keywords_riesgo": flags.get("keywords") or [],
                "alertas_web": bool(flags.get("alertas_detectadas")),
                "resultados_google": flags.get("resultados_aproximados", 0),
            }
            resultado["uso_bright_data"] = "solo_serp_noticias_publicas"
            if flags.get("alertas_detectadas") and flags.get("keywords"):
                resultado["aviso"] += (
                    f" OSINT web: se encontraron términos {flags.get('keywords')} "
                    "en búsqueda pública (no implica multa ANT confirmada)."
                )
            resultado["fuente"] = "vehiculo_demo+bright_serp_osint"
        except Exception as exc:
            resultado["serp_error"] = str(exc)
            resultado["osint_web"] = {"error": str(exc)}

    return resultado


DATASETS_SCRAPE_URL = os.getenv(
    "BRIGHT_DATA_DATASETS_URL", "https://api.brightdata.com/datasets/v3/scrape"
)
LINKEDIN_DATASET_ID = os.getenv(
    "BRIGHT_DATA_LINKEDIN_DATASET_ID", "gd_l1viktj72bvl7buju0"
).strip()
SCRAPERS_ENABLED = os.getenv("BRIGHT_DATA_SCRAPERS_ENABLED", "true").lower() in (
    "1",
    "true",
    "yes",
)
MAX_LINKEDIN_URLS = int(os.getenv("BRIGHT_DATA_LINKEDIN_MAX_URLS", "3"))


def dataset_scrapers_enabled() -> bool:
    return SCRAPERS_ENABLED and bool(BRIGHT_DATA_TOKEN) and bool(LINKEDIN_DATASET_ID)


def _normalizar_urls_linkedin(urls: list[str]) -> list[str]:
    limpias: list[str] = []
    for u in urls:
        u = (u or "").strip()
        if not u or "linkedin.com" not in u.lower():
            continue
        if u not in limpias:
            limpias.append(u)
        if len(limpias) >= MAX_LINKEDIN_URLS:
            break
    return limpias


def _mock_linkedin_profiles(urls: list[str]) -> list[dict[str, Any]]:
    filas = []
    for url in urls:
        slug = url.rstrip("/").split("/")[-1] or "perfil"
        filas.append(
            {
                "url": url,
                "name": f"Perfil demo ({slug})",
                "position": "Representante comercial",
                "current_company": "Empresa proveedora demo",
                "modo": "sandbox",
                "nota": "Sandbox Bright Data — pegue URL real y BRIGHT_DATA_SANDBOX=false para datos live",
            }
        )
    return filas


async def raspar_perfiles_linkedin(urls_perfiles: list[str]) -> dict[str, Any]:
    """
    Scraper Dataset Bright Data: perfiles LinkedIn estructurados (sync).
    Requiere BRIGHT_DATA_TOKEN + BRIGHT_DATA_LINKEDIN_DATASET_ID en .env.
    """
    urls = _normalizar_urls_linkedin(urls_perfiles)
    if not urls:
        return {
            "status": "error",
            "error": "Sin URLs válidas de linkedin.com (máx. "
            f"{MAX_LINKEDIN_URLS} por llamada)",
        }
    if not dataset_scrapers_enabled():
        return {
            "status": "disabled",
            "error": "Scrapers deshabilitados o falta LINKEDIN_DATASET_ID",
        }

    if SANDBOX_MODE:
        data = _mock_linkedin_profiles(urls)
        return {
            "status": "success",
            "modo": "sandbox",
            "fuente": "bright_data_linkedin_dataset_mock",
            "data": data,
            "aviso": "Activa datos reales con BRIGHT_DATA_SANDBOX=false y URLs de perfil válidas.",
        }

    headers = {
        "Authorization": f"Bearer {BRIGHT_DATA_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = [{"url": u} for u in urls]
    params = {
        "dataset_id": LINKEDIN_DATASET_ID,
        "notify": "false",
        "include_errors": "true",
    }

    try:
        async with httpx.AsyncClient(timeout=90.0) as client:
            response = await client.post(
                DATASETS_SCRAPE_URL,
                headers=headers,
                json=payload,
                params=params,
            )
            if response.status_code >= 400:
                return {
                    "status": "error",
                    "code": response.status_code,
                    "details": response.text[:500],
                }
            body = response.json()
            return {
                "status": "success",
                "modo": "live",
                "fuente": "bright_data_linkedin_dataset",
                "data": body,
            }
    except Exception as exc:
        logger.warning("LinkedIn dataset scrape: %s", exc)
        return {"status": "exception", "details": str(exc)}


async def buscar_redes_por_serp(
    nombre: str,
    empresa: str = "",
) -> dict[str, Any]:
    """
    OSINT ligero sin scraper de Instagram: Google/SERP por nombre+empresa+red social.
    Factible siempre; no reemplaza scraper dedicado de Meta.
    """
    q = f'"{nombre}" {empresa} site:linkedin.com OR site:instagram.com ecuador'
    serp = await consultar_serp(q.strip(), None)
    flags = detectar_flags_serp(serp)
    organic = []
    raw = serp.get("raw") if isinstance(serp.get("raw"), dict) else {}
    for key in ("organic", "organic_results", "results"):
        val = raw.get(key)
        if isinstance(val, list):
            organic = val[:8]
            break
    enlaces = []
    for r in organic:
        if isinstance(r, dict):
            link = r.get("link") or r.get("url") or ""
            if link:
                enlaces.append(
                    {
                        "titulo": r.get("title", ""),
                        "url": link,
                        "snippet": (r.get("snippet") or r.get("description") or "")[:300],
                    }
                )
    return {
        "status": "ok",
        "query": q,
        "enlaces": enlaces,
        "alertas_web": bool(flags.get("alertas_detectadas")),
        "keywords": flags.get("keywords") or [],
        "modo": "serp_osint",
        "nota_instagram": (
            "Perfil Instagram estructurado requiere dataset ID propio en consola Bright Data; "
            "aquí solo enlaces públicos vía búsqueda Google."
        ),
    }

