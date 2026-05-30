"""Sube visitas/alertas de SQLite local a Supabase (para que BAND en Cloud Run vea datos)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND / "src"))

import bootstrap_env  # noqa: E402

from services.db_sync import run_sync  # noqa: E402


def main() -> int:
    print("=" * 60)
    print("  VigilOS — Sync SQLite local -> Supabase")
    print("=" * 60)
    result = run_sync()
    if result.get("ok"):
        print("[OK] Sincronizacion completada")
        for table, st in (result.get("tables") or {}).items():
            print(f"  {table}: pushed={st.get('pushed')} pulled={st.get('pulled')} merged={st.get('merged')}")
        return 0
    print("[ERROR]", result.get("error", result))
    print("Revise internet y REMOTE_DATABASE_URL en .env")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
