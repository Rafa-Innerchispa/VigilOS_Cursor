import asyncio
import base64
import logging
import os
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_ROOT / ".env")
load_dotenv(_ROOT / ".env.local", override=True)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("vigilos_local_bridge")

app = FastAPI(
    title="VigilOS Local Hardware Bridge",
    version="1.0.0",
    description="Puente Hikvision local para VigilOS_Cursor (puerto host 8081)",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

HIK_CAM_IP = os.getenv("HIK_CAM_IP", "192.168.1.10")
HIK_DOOR_IP = os.getenv("HIK_DOOR_IP", "192.168.1.11")
HIK_USER = os.getenv("HIK_USER", "admin")
HIK_PASS = os.getenv("HIK_PASS", "")
HIK_SNAPSHOT_PATH = "/ISAPI/Streaming/channels/101/picture"

PLACEHOLDER_B64 = (
    "/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAP///////////////////////////////////"
    "///////////////////////////////////////////////////wgALCAABAAEBAREA/8Q"
    "AFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPxA="
)


async def capturar_snapshot_camara(ip: str, etiqueta: str) -> dict[str, Any]:
    url = f"http://{ip}{HIK_SNAPSHOT_PATH}"
    logger.info("Capturando snapshot %s (%s)", etiqueta, ip)
    try:
        auth = httpx.DigestAuth(HIK_USER, HIK_PASS)
        async with httpx.AsyncClient(timeout=4.0) as client:
            resp = await client.get(url, auth=auth)
            if resp.status_code == 200 and resp.content:
                encoded = base64.b64encode(resp.content).decode("ascii")
                return {
                    "fuente": etiqueta,
                    "ip": ip,
                    "base64": encoded,
                    "status": 200,
                    "mock": False,
                }
            logger.warning("HTTP %s desde %s (%s)", resp.status_code, etiqueta, ip)
            return {
                "fuente": etiqueta,
                "ip": ip,
                "base64": PLACEHOLDER_B64,
                "status": resp.status_code,
                "mock": True,
                "error": f"HTTP {resp.status_code}",
            }
    except Exception as exc:
        logger.warning("Error %s (%s): %s", etiqueta, ip, exc)
        return {
            "fuente": etiqueta,
            "ip": ip,
            "base64": PLACEHOLDER_B64,
            "status": 0,
            "mock": True,
            "error": str(exc),
        }


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "bridge": "VigilOS_Cursor",
        "config": {
            "hik_cam_ip": HIK_CAM_IP,
            "hik_door_ip": HIK_DOOR_IP,
            "hik_user": HIK_USER,
        },
    }


@app.get("/snapshots")
async def get_snapshots():
    lpr, puerta = await asyncio.gather(
        capturar_snapshot_camara(HIK_CAM_IP, "cam_lpr"),
        capturar_snapshot_camara(HIK_DOOR_IP, "door_terminal"),
    )
    return {"lpr": lpr, "puerta": puerta}


@app.get("/snapshots/lpr")
async def get_lpr():
    return await capturar_snapshot_camara(HIK_CAM_IP, "cam_lpr")


@app.get("/snapshots/door")
async def get_door():
    return await capturar_snapshot_camara(HIK_DOOR_IP, "door_terminal")
