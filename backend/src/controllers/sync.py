from fastapi import APIRouter

from services import db_sync

router = APIRouter(tags=["sync"])


@router.get("/status")
async def estado_sync():
    return db_sync.sync_status()


@router.post("/run")
async def ejecutar_sync():
    return db_sync.run_sync()
