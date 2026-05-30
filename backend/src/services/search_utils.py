"""Utilidades de búsqueda global (admin / lobby): tokens, acentos, Persona y acompañantes."""

from __future__ import annotations

import re
import unicodedata

from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

import models

_VISITA_COLS = (
    models.Visita.cedula,
    models.Visita.visitor_name,
    models.Visita.placa,
    models.Visita.torre,
    models.Visita.departamento,
    models.Visita.correo_visitante,
    models.Visita.empresa_proveedor,
    models.Visita.motivo_visita,
    models.Visita.acompanantes,
    models.Visita.marca_vehiculo,
    models.Visita.color_vehiculo,
)


def normalize_search_text(text: str) -> str:
    if not text:
        return ""
    nfd = unicodedata.normalize("NFD", text)
    sin_acentos = "".join(c for c in nfd if unicodedata.category(c) != "Mn")
    return sin_acentos.lower().strip()


def tokenize_query(q: str) -> list[str]:
    """Palabras de al menos 2 caracteres; si no hay, usa el término completo."""
    raw = (q or "").strip()
    if len(raw) < 2:
        return []
    norm = normalize_search_text(raw)
    tokens = [t for t in re.split(r"\s+", norm) if len(t) >= 2]
    if tokens:
        return tokens
    return [norm] if len(norm) >= 2 else []


def build_visita_token_filter(tokens: list[str]):
    """Cada token debe coincidir en al menos un campo de la visita."""
    if not tokens:
        return None
    per_token = []
    for token in tokens:
        per_token.append(or_(*(col.ilike(f"%{token}%") for col in _VISITA_COLS)))
    return and_(*per_token)


def cedulas_from_personas(db: Session, tokens: list[str]) -> list[str]:
    q = db.query(models.Persona.cedula)
    for token in tokens:
        q = q.filter(models.Persona.nombre_completo.ilike(f"%{token}%"))
    return [r[0] for r in q.all() if r[0]]


def visita_ids_from_acompanantes(db: Session, tokens: list[str]) -> list[str]:
    q = db.query(models.Acompanante.visita_id).distinct()
    for token in tokens:
        q = q.filter(
            or_(
                models.Acompanante.nombre.ilike(f"%{token}%"),
                models.Acompanante.cedula.ilike(f"%{token}%"),
            )
        )
    return [r[0] for r in q.all() if r[0]]
