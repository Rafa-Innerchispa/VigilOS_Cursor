"""Comprueba que VigilOS_Cursor y VigilOS_Cursor - Antigravity no comparten Supabase."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AG = ROOT.parent / "VigilOS_Cursor - Antigravity"


def ref_from_env(path: Path) -> str | None:
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    m = re.search(r"SUPABASE_(?:DEV_)?PROJECT_REF=(\w+)", text)
    if m:
        return m.group(1)
    m = re.search(r"postgres\.(\w+)\:", text)
    if m:
        return m.group(1)
    m = re.search(r"@db\.(\w+)\.supabase", text)
    return m.group(1) if m else None


def main() -> None:
    c = ref_from_env(ROOT / ".env")
    a = ref_from_env(AG / ".env")
    print("VigilOS_Cursor          ->", c or "?")
    print("VigilOS_Cursor - Antigravity ->", a or "?")
    if c and a and c == a:
        print("\n[ERROR] Misma base Supabase en ambas carpetas. Corrija .env.")
        raise SystemExit(1)
    print("\n[OK] Bases Supabase distintas (cbkd Oregon vs rbxf Virginia esperado).")


if __name__ == "__main__":
    main()
