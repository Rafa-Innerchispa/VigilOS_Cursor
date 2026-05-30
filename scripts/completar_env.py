"""
Añade al .env de la raíz las variables que falten (desde .env.cursor.example).
No sobrescribe valores que ya existan.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / ".env"
TEMPLATE = ROOT / ".env.cursor.example"


def parse_env(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        key, _, val = s.partition("=")
        out[key.strip()] = val
    return out


def main() -> None:
    if not ENV.exists():
        if TEMPLATE.exists():
            ENV.write_text(TEMPLATE.read_text(encoding="utf-8"), encoding="utf-8")
            print(f"[+] Creado {ENV.name} desde plantilla")
        else:
            raise SystemExit("No existe .env ni .env.cursor.example")

    current = parse_env(ENV)
    template = parse_env(TEMPLATE) if TEMPLATE.exists() else {}

    added: list[str] = []
    for key, val in template.items():
        if key not in current:
            added.append(f"{key}={val}")

    if not added:
        print("[OK] .env ya tiene todas las claves de la plantilla")
        return

    block = "\n# --- Variables añadidas por scripts/completar_env.py ---\n" + "\n".join(added) + "\n"
    with ENV.open("a", encoding="utf-8") as f:
        f.write(block)
    print(f"[+] Añadidas {len(added)} variables a {ENV.name}:")
    for line in added:
        k = line.split("=", 1)[0]
        print(f"    - {k}")


if __name__ == "__main__":
    main()
