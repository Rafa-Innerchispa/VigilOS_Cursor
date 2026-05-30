import bootstrap_env  # noqa: F401 — debe ir antes del resto de imports del proyecto

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.requests import Request

from controllers import (
    band_agent,
    hackathon,
    identity,
    scraper,
    speech,
    sync,
    sistema,
    triggerware,
    visita,
    vision,
)
from database import db_mode_ctx, init_db
from services.aiml_client import intelligence_status

# Inicializar tablas de la base de datos (SQLite o PostgreSQL)
init_db()

from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(app: FastAPI):
    from services import db_sync

    # Primero responde la garita (SQLite); sync a nube después (no bloquear pantalla)
    db_sync.start_periodic_sync()
    yield


app = FastAPI(
    title="VigilOS Cursor API",
    version="1.0.0",
    description="Motor de riesgo VigilOS — Bright Data + Gemini + OpenAI",
    lifespan=lifespan,
)


@app.middleware("http")
async def vigil_db_mode_middleware(request: Request, call_next):
    mode = request.headers.get("x-vigilos-mode", "local").lower()
    if mode not in ("local", "cloud"):
        mode = "local"
    token = db_mode_ctx.set(mode)
    try:
        return await call_next(request)
    finally:
        db_mode_ctx.reset(token)


@app.middleware("http")
async def vigil_inteligencia_middleware(request: Request, call_next):
    from services.intelligence_ctx import reset_intel_override, set_intel_override

    hdr = (request.headers.get("x-vigil-inteligencia") or "").strip().lower()
    token = None
    if hdr in ("aiml", "direct"):
        token = set_intel_override(hdr)
    try:
        return await call_next(request)
    finally:
        if token is not None:
            reset_intel_override(token)


CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5175",
    "http://127.0.0.1:5175",
]
_extra_origins = os.getenv("CORS_ORIGINS", "")
if _extra_origins:
    CORS_ORIGINS.extend(
        origin.strip()
        for origin in _extra_origins.split(",")
        if origin.strip() and origin.strip() not in CORS_ORIGINS
    )

# Configuración definitiva de CORS: permite cualquier origen http/https con credenciales para evitar bloqueos en el MVP/Hackathon
allow_all = os.getenv("CORS_ALLOW_ALL", "true").lower() in ("1", "true", "yes")

if allow_all:
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=r"https?://.*",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
else:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.include_router(visita.router, prefix="/api/visita")
app.include_router(visita.router, prefix="/api/v1/visita")
app.include_router(scraper.router, prefix="/api/scraper")
app.include_router(scraper.router, prefix="/api/v1/scraper")
app.include_router(identity.router, prefix="/api")
app.include_router(identity.router, prefix="/api/v1")
app.include_router(vision.router, prefix="/api/vision")
app.include_router(vision.router, prefix="/api/v1/vision")
app.include_router(sync.router, prefix="/api/sync")
app.include_router(sync.router, prefix="/api/v1/sync")
app.include_router(hackathon.router, prefix="/api/v1")
app.include_router(hackathon.router, prefix="/api")
app.include_router(sistema.router, prefix="/api/v1")
app.include_router(sistema.router, prefix="/api")
app.include_router(speech.router, prefix="/api/v1")
app.include_router(speech.router, prefix="/api")
app.include_router(triggerware.router, prefix="/api/v1")
app.include_router(triggerware.router, prefix="/api")
app.include_router(band_agent.router, prefix="/agent/v1")


@app.get("/")
async def root():
    return {
        "status": "ok",
        "proyecto": "VigilOS",
        "health": "/health",
        "docs": "/docs",
        "band_portal": "/agent/v1/portal",
        "band_summary": "/agent/v1/summary",
        "band_query": "POST /agent/v1/query",
        "band_alerts": "/agent/v1/alerts",
    }


@app.get("/health")
async def health():
    from database import DATABASE_URL, SessionLocal, database_info
    from services import db_sync
    import models

    visitas_local = None
    if DATABASE_URL.startswith("sqlite"):
        db = SessionLocal()
        try:
            visitas_local = {
                "total": db.query(models.Visita).count(),
                "dentro": db.query(models.Visita)
                .filter(models.Visita.estado == "dentro")
                .count(),
                "esperado": db.query(models.Visita)
                .filter(models.Visita.estado == "esperado")
                .count(),
                "salido": db.query(models.Visita)
                .filter(models.Visita.estado == "salido")
                .count(),
                "usuarios": db.query(models.Usuario).count(),
            }
        finally:
            db.close()

    return {
        "status": "ok",
        "version": "1.0.0",
        "proyecto": "VigilOS_Cursor",
        "database": database_info(),
        "visitas_local": visitas_local,
        "sync": db_sync.sync_status(),
        "services": {
            "bright_data": "activo" if os.getenv("BRIGHT_DATA_TOKEN") else "sin_token",
            "gemini": "activo" if os.getenv("GEMINI_API_KEY") else "sin_api_key",
            "openai": "activo" if os.getenv("OPENAI_API_KEY") else "sin_api_key",
            "aiml_api": "activo" if os.getenv("AIML_API_KEY") else "sin_api_key",
            "speechmatics": "activo" if os.getenv("SPEECHMATICS_API_KEY") else "sin_api_key",
            "inteligencia": intelligence_status(),
            "hardware": {
                "hik_cam_ip": os.getenv("HIK_CAM_IP", "192.168.1.10"),
                "hik_door_ip": os.getenv("HIK_DOOR_IP", "192.168.1.11"),
            },
            "sandbox_identidad": os.getenv("BRIGHT_DATA_SANDBOX", "true"),
            "smtp": "activo"
            if all(
                os.getenv(k)
                for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASS", "SMTP_FROM")
            )
            else "sin_configurar",
        },
    }
