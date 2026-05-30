"""Llamadas multimodal y texto vía AI/ML API (mismo contrato OpenAI)."""

from __future__ import annotations

import logging
from typing import Any

from services.aiml_client import MODEL_GEMINI, get_aiml_client, intelligence_via_aiml

logger = logging.getLogger(__name__)


def _b64_url(b64: str, mime: str = "image/jpeg") -> str:
    if b64.startswith("data:"):
        return b64
    return f"data:{mime};base64,{b64}"


async def generar_texto_aiml(
    *,
    model: str,
    prompt: str,
    max_tokens: int = 800,
    temperature: float = 0.3,
    json_mode: bool = False,
) -> str:
    client = get_aiml_client()
    kwargs: dict[str, Any] = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    resp = await client.chat.completions.create(**kwargs)
    return (resp.choices[0].message.content or "").strip()


async def generar_multimodal_aiml(
    *,
    model: str,
    prompt: str,
    images_b64: list[str],
    mime: str = "image/jpeg",
) -> str:
    """Un prompt de texto + N imágenes; todas vía AIML API."""
    content: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
    for img in images_b64:
        if img:
            content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": _b64_url(img, mime)},
                }
            )
    client = get_aiml_client()
    resp = await client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": content}],
    )
    return (resp.choices[0].message.content or "").strip()


async def generar_como_gemini_legacy(parts: list[Any]) -> str:
    """
    Adaptador: misma interfaz que gemini._generate_async(parts)
    parts = [str prompt, dict mime/data, ...]
    """
    if not intelligence_via_aiml():
        raise RuntimeError("AIML no activo")

    prompt = ""
    images: list[str] = []
    mime = "image/jpeg"
    for p in parts:
        if isinstance(p, str):
            prompt = p
        elif isinstance(p, dict) and "data" in p:
            images.append(str(p["data"]))
            mime = p.get("mime_type") or mime

    return await generar_multimodal_aiml(
        model=MODEL_GEMINI,
        prompt=prompt,
        images_b64=images,
        mime=mime,
    )
