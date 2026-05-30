"""Compara datos: SQLite local vs Supabase vs lo que ve BAND en Cloud."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND / "src"))

import bootstrap_env  # noqa: E402

import sqlite3
from sqlalchemy import create_engine, text

db_path = BACKEND / "vigilos_cursor.db"
print("=" * 60)
print("  DIAGNOSTICO VigilOS — donde estan los datos")
print("=" * 60)

if db_path.exists():
    c = sqlite3.connect(db_path)
    v = c.execute("SELECT COUNT(*) FROM visitas").fetchone()[0]
    d = c.execute("SELECT COUNT(*) FROM visitas WHERE estado='dentro'").fetchone()[0]
    e = c.execute("SELECT COUNT(*) FROM visitas WHERE estado='esperado'").fetchone()[0]
    a = c.execute("SELECT COUNT(*) FROM security_alerts").fetchone()[0]
    print(f"\n[PC] SQLite local ({db_path.name}):")
    print(f"  visitas total:     {v}")
    print(f"  estado 'dentro':   {d}")
    print(f"  estado 'esperado': {e}")
    print(f"  alertas seguridad: {a}")
    print("  Ultimas visitas:")
    for row in c.execute(
        "SELECT visitor_name, empresa_proveedor, estado, nivel_riesgo "
        "FROM visitas ORDER BY timestamp DESC LIMIT 5"
    ):
        print(f"    - {row}")
    c.close()
else:
    print("\n[PC] No existe vigilos_cursor.db")

import os

remote = os.getenv("REMOTE_DATABASE_URL", "").strip()
if remote:
    print(f"\n[NUBE] Supabase (lo que lee Cloud Run / BAND):")
    print(f"  host: db.cbkdvwqoszqercmrjygh.supabase.co")
    try:
        eng = create_engine(remote, pool_pre_ping=True)
        with eng.connect() as conn:
            v2 = conn.execute(text("SELECT COUNT(*) FROM visitas")).scalar()
            a2 = conn.execute(text("SELECT COUNT(*) FROM security_alerts")).scalar()
            try:
                d2 = conn.execute(
                    text("SELECT COUNT(*) FROM visitas WHERE estado='dentro'")
                ).scalar()
                e2 = conn.execute(
                    text("SELECT COUNT(*) FROM visitas WHERE estado='esperado'")
                ).scalar()
            except Exception:
                d2 = e2 = "?"
            print(f"  visitas total:     {v2}")
            print(f"  estado 'dentro':   {d2}")
            print(f"  estado 'esperado': {e2}")
            print(f"  alertas seguridad: {a2}")
    except Exception as exc:
        print(f"  ERROR conectando: {exc}")
        print("  (Sin internet o Supabase pausado)")
else:
    print("\n[NUBE] REMOTE_DATABASE_URL no configurada")

print("\n" + "=" * 60)
print("  Si PC tiene datos y NUBE = 0 -> ejecute sincronizar_y_probar_band.bat")
print("=" * 60)
