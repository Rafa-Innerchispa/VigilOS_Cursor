"""Prueba conexion a Supabase (directa y pooler). Ejecutar desde la raiz del proyecto."""
from __future__ import annotations

import os
import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))
os.chdir(ROOT / "backend")

import bootstrap_env  # noqa: F401
from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from sqlalchemy import create_engine, text

from database import REMOTE_DATABASE_URL, remote_engine, remote_database_info


def _probe(label: str, url: str) -> bool:
    if not url:
        return False
    host = url.split("@")[-1].split("/")[0].split(":")[0]
    try:
        socket.getaddrinfo(host, 5432)
        dns = "OK"
    except socket.gaierror as e:
        dns = f"DNS falla ({e})"
    print(f"\n--- {label} ---")
    print(f"  host: {host}")
    print(f"  DNS Python: {dns}")
    try:
        eng = create_engine(url, connect_args={"connect_timeout": 10})
        with eng.connect() as c:
            n = c.execute(text("select count(*) from visitas")).scalar()
            print(f"  Conexion: OK — visitas en nube: {n}")
        return True
    except Exception as exc:
        print(f"  Conexion: FALLO — {exc}")
        return False


def main() -> None:
    print("VigilOS_Cursor — diagnostico Supabase")
    info = remote_database_info()
    if info:
        print(
            f"  linea: {info.get('linea')} ref={info.get('proyecto_ref')} "
            f"region={info.get('region')}"
        )
    pooler = os.getenv("REMOTE_DATABASE_POOLER_URL", "").strip()
    direct = os.getenv("REMOTE_DATABASE_URL", "").strip()

    ok = False
    if pooler:
        ok = _probe("Pooler (REMOTE_DATABASE_POOLER_URL)", pooler) or ok
    if direct:
        ok = _probe("Directa (REMOTE_DATABASE_URL)", direct) or ok
    if remote_engine is not None:
        print("\nEngine remoto del backend: inicializado")
    else:
        print("\nEngine remoto del backend: NO inicializado (revisa .env y reinicia)")

    if not ok:
        print(
            "\nSiguiente paso: supabase.com (pcdoctorgye) → cbkdvwqoszqercmrjygh → "
            "Connect → Session pooler → host aws-1-us-west-2.pooler.supabase.com"
        )
        sys.exit(1)
    print("\nListo. Reinicie backend y use Sincronizar en la garita.")


if __name__ == "__main__":
    main()
