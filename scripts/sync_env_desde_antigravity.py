"""Fusiona .env de VigilOS_Cursor - Antigravity -> VigilOS_Cursor/.env (conserva BAND del destino)."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT.parent / "VigilOS_Cursor - Antigravity" / ".env"
DST = ROOT / ".env"

PRESERVE_KEYS = {
    "BAND_API_KEY",
    "BAND_AGENT_UUID",
    "BAND_AGENT_HANDLE",
}

EXTRA_BLOCK = """
# --- Cloudflare tunel NOMBRADO (URL fija, no trycloudflare) ---
CLOUDFLARE_TUNNEL_TOKEN=
CLOUDFLARE_TUNNEL_MODE=named

# --- BAND / LabLab (POST /agent/v1/query, GET /agent/v1/alerts) ---
BAND_API_KEY=
BAND_AGENT_UUID=d153a736-baa6-459f-a7a3-948a2eb9b700
BAND_AGENT_HANDLE=@rafagye/ralphi-ia
"""


def parse_env(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if "=" not in s:
            continue
        k, _, v = s.partition("=")
        out[k.strip()] = v
    return out


def format_env(base_text: str, merged: dict[str, str], preserve: dict[str, str]) -> str:
    lines = base_text.splitlines()
    seen: set[str] = set()
    out_lines: list[str] = []

    for line in lines:
        s = line.strip()
        if s and not s.startswith("#") and "=" in s:
            k = s.split("=", 1)[0].strip()
            if k in merged:
                if k in preserve and preserve[k].strip():
                    out_lines.append(f"{k}={preserve[k]}")
                else:
                    out_lines.append(f"{k}={merged[k]}")
                seen.add(k)
                continue
        out_lines.append(line)

    for k, v in merged.items():
        if k not in seen:
            out_lines.append(f"{k}={v}")
            seen.add(k)

    for block_line in EXTRA_BLOCK.strip().splitlines():
        if not block_line.strip() or block_line.strip().startswith("#"):
            out_lines.append(block_line)
            continue
        k = block_line.split("=", 1)[0].strip()
        if k in seen:
            continue
        if k in preserve and preserve[k].strip():
            out_lines.append(f"{k}={preserve[k]}")
        else:
            out_lines.append(block_line)
        seen.add(k)

    text = "\n".join(out_lines)
    if not text.endswith("\n"):
        text += "\n"
    return text


def main() -> None:
    if not SRC.is_file():
        raise SystemExit(f"No existe {SRC}")
    src_text = SRC.read_text(encoding="utf-8")
    src_map = parse_env(src_text)

    preserve: dict[str, str] = {}
    if DST.is_file():
        dst_map = parse_env(DST.read_text(encoding="utf-8"))
        for k in PRESERVE_KEYS:
            if dst_map.get(k, "").strip():
                preserve[k] = dst_map[k]

    # No sobrescribir REMOTE_DATABASE_URL: VigilOS_Cursor usa cbkd Oregon (pcdoctorgye)

    # Forzar URL estable de AntiGravity
    src_map["VIGILOS_PUBLIC_URL"] = "https://vigilos-api.pcdoctor.ai"
    if "CLOUDFLARE_TUNNEL_MODE" not in src_map:
        src_map["CLOUDFLARE_TUNNEL_MODE"] = "named"

    for k, v in parse_env(EXTRA_BLOCK).items():
        if k not in src_map:
            src_map[k] = v

    out = format_env(src_text, src_map, preserve)
    DST.write_text(out, encoding="utf-8")
    print(f"[OK] Escrito {DST}")
    print(f"     VIGILOS_PUBLIC_URL={src_map.get('VIGILOS_PUBLIC_URL', '')}")
    for k in PRESERVE_KEYS:
        ok = bool(preserve.get(k, "").strip() or parse_env(out).get(k, "").strip())
        print(f"     {k}: {'configurada' if ok else 'PENDIENTE (pegue en .env)'}")


if __name__ == "__main__":
    main()
