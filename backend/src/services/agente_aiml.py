"""Agente Claude (AI/ML API) con tool-use sobre Bright Data."""

from __future__ import annotations

import json
import logging

from services import bright_data
from services.aiml_client import MODEL_CLAUDE, aiml_configured, get_aiml_client

logger = logging.getLogger(__name__)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "buscar_web",
            "description": "Busca en Google reputación/noticias de una empresa en Ecuador (Bright Data SERP).",
            "parameters": {
                "type": "object",
                "properties": {"consulta": {"type": "string"}},
                "required": ["consulta"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "raspar_pagina",
            "description": "Extrae texto de una URL con Bright Data Web Unlocker.",
            "parameters": {
                "type": "object",
                "properties": {"url": {"type": "string"}},
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "investigar_linkedin_visitante",
            "description": (
                "Extrae datos estructurados de perfiles LinkedIn (nombre, cargo, empresa). "
                "Solo si tienes URLs de perfil linkedin.com/in/..."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "urls": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "URLs de perfiles LinkedIn (máx. 3)",
                    }
                },
                "required": ["urls"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "buscar_presencia_redes",
            "description": (
                "Busca en Google enlaces públicos a LinkedIn/Instagram del visitante o empresa "
                "(no scrapea Instagram directamente)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "nombre": {"type": "string"},
                    "empresa": {"type": "string"},
                },
                "required": ["nombre"],
            },
        },
    },
]


async def _ejecutar_herramienta(nombre: str, args: dict) -> str:
    if nombre == "buscar_web":
        consulta = args.get("consulta", "")
        res = await bright_data.consultar_serp(consulta)
        organic = (res.get("raw") or {}).get("organic_results") or []
        if not isinstance(organic, list):
            organic = []
        lineas = []
        for r in organic[:5]:
            if isinstance(r, dict):
                lineas.append(
                    f"{r.get('title', '')}: {r.get('link', '')}\n{r.get('snippet', '')}"
                )
        wu = res.get("web_unlocker") or {}
        if wu.get("text"):
            lineas.append(f"\n[Web Unlocker]\n{str(wu.get('text'))[:2000]}")
        return "\n".join(lineas) or "Sin resultados SERP."
    if nombre == "raspar_pagina":
        url = args.get("url", "")
        res = await bright_data.investigar_empresa_web_unlocker(url)
        return str(res.get("text", res.get("error", "")))[:3000]
    if nombre == "investigar_linkedin_visitante":
        urls = args.get("urls") or []
        if not isinstance(urls, list):
            urls = [str(urls)]
        res = await bright_data.raspar_perfiles_linkedin(urls)
        if res.get("status") == "success":
            import json as _json

            return _json.dumps(res.get("data"), ensure_ascii=False)[:4000]
        return str(res)[:2000]
    if nombre == "buscar_presencia_redes":
        res = await bright_data.buscar_redes_por_serp(
            args.get("nombre", ""),
            args.get("empresa", ""),
        )
        import json as _json

        return _json.dumps(res, ensure_ascii=False)[:4000]
    return "Herramienta desconocida."


async def investigar_visitante(
    nombre_visitante: str,
    empresa: str,
    cedula: str | None = None,
) -> dict:
    if not aiml_configured():
        return {
            "riesgo": "MEDIO",
            "reporte": "AIML_API_KEY no configurada",
            "empresa_confiable": None,
        }

    sistema = (
        "Agente de inteligencia VigilOS. Investiga la empresa del visitante con las herramientas. "
        "Al terminar responde SOLO JSON: "
        '{"riesgo":"BAJO|MEDIO|ALTO","score":0-100,"empresa_confiable":true/false,'
        '"alertas_reputacion":[],"resumen_reputacion":"texto en español"}'
    )
    user_msg = f"Visitante: {nombre_visitante}. Empresa: {empresa}."
    if cedula:
        user_msg += f" Cédula: {cedula}."

    msgs: list = [
        {"role": "system", "content": sistema},
        {"role": "user", "content": user_msg},
    ]

    try:
        client = get_aiml_client()
        for _ in range(6):
            resp = await client.chat.completions.create(
                model=MODEL_CLAUDE,
                messages=msgs,
                tools=TOOLS,
                tool_choice="auto",
            )
            msg = resp.choices[0].message
            entry: dict = {"role": "assistant", "content": msg.content or ""}
            if msg.tool_calls:
                entry["tool_calls"] = [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in msg.tool_calls
                ]
            msgs.append(entry)

            if not msg.tool_calls:
                text = (msg.content or "").strip()
                text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                try:
                    return json.loads(text)
                except json.JSONDecodeError:
                    return {
                        "riesgo": "MEDIO",
                        "reporte": text,
                        "resumen_reputacion": text,
                    }

            for tc in msg.tool_calls:
                fn = tc.function
                args = json.loads(fn.arguments or "{}")
                result = await _ejecutar_herramienta(fn.name, args)
                msgs.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": result,
                    }
                )
    except Exception as exc:
        logger.warning("investigar_visitante: %s", exc)
        return {
            "riesgo": "MEDIO",
            "reporte": str(exc),
            "resumen_reputacion": "Investigación limitada por error técnico.",
        }

    return {
        "riesgo": "BAJO",
        "reporte": "Sin conclusión del agente",
        "resumen_reputacion": "",
    }
