"""Copia usuarios de SQLite local a Supabase (login portal jueces)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))

from services import db_sync  # noqa: E402

if __name__ == "__main__":
    out = db_sync.push_usuarios_to_remote()
    print(out)
    raise SystemExit(0 if out.get("ok") else 1)
