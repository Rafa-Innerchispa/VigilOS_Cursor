"""Túnel Cloudflare: nombrado (URL fija) o rápido (trycloudflare + actualiza .env)."""
from __future__ import annotations

import os
import re
import subprocess
import sys
import time


def _load_env_value(key: str) -> str:
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    env_path = os.path.join(root, ".env")
    if not os.path.exists(env_path):
        return ""
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip().startswith(f"{key}="):
                return line.split("=", 1)[1].strip().strip('"')
    return ""


def _run_named_tunnel(token: str) -> None:
    print("[+] Modo TUNEL NOMBRADO (URL fija en VIGILOS_PUBLIC_URL)")
    print("[+] No se modificara .env — use la hostname configurada en Cloudflare.")
    public = _load_env_value("VIGILOS_PUBLIC_URL")
    if public:
        print(f"[+] URL publica esperada: {public}")
    else:
        print("[WARN] VIGILOS_PUBLIC_URL vacio — defina ej. https://vigilos-api.pcdoctor.ai")

    use_npx = True
    try:
        subprocess.run(
            "where cloudflared",
            shell=True,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        use_npx = False
    except Exception:
        pass

    if use_npx:
        cmd = ["npx", "--yes", "cloudflared", "tunnel", "run", "--token", token]
    else:
        cmd = ["cloudflared", "tunnel", "run", "--token", token]

    print("[ATENCION] Deje esta ventana abierta. Ctrl+C detiene el tunel.\n")
    proc = subprocess.Popen(cmd)
    try:
        proc.wait()
    except KeyboardInterrupt:
        proc.terminate()


def _run_quick_tunnel() -> None:
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    env_path = os.path.join(root_dir, ".env")
    logs_dir = os.path.join(root_dir, "logs")
    os.makedirs(logs_dir, exist_ok=True)
    log_file = os.path.join(logs_dir, "cloudflare_tunnel.log")

    if os.path.exists(log_file):
        try:
            os.remove(log_file)
        except OSError:
            pass

    print("[+] Modo TUNEL RAPIDO (trycloudflare — URL cambia al cerrar)")
    print("[+] Garita :5175 y bridge :8081 NO pasan por este tunel.")

    use_npx = True
    try:
        subprocess.run(
            "where cloudflared",
            shell=True,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        use_npx = False
    except Exception:
        pass

    if use_npx:
        cmd = ["npx", "--yes", "cloudflared", "tunnel", "--url", "http://127.0.0.1:8001"]
    else:
        cmd = ["cloudflared", "tunnel", "--url", "http://127.0.0.1:8001"]

    creationflags = subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0
    with open(log_file, "w", encoding="utf-8") as lf:
        proc = subprocess.Popen(cmd, stdout=lf, stderr=lf, creationflags=creationflags)

    url_pattern = re.compile(r"https://[a-zA-Z0-9\-]+\.trycloudflare\.com")
    url = None
    for _ in range(60):
        if os.path.exists(log_file):
            try:
                with open(log_file, "r", encoding="utf-8", errors="ignore") as f:
                    match = url_pattern.search(f.read())
                    if match:
                        url = match.group(0)
                        break
            except OSError:
                pass
        time.sleep(0.5)

    if not url:
        print("[ERROR] No se detecto URL. Revise logs/cloudflare_tunnel.log")
        try:
            proc.wait()
        except KeyboardInterrupt:
            proc.terminate()
        return

    print(f"\n   URL detectada: {url}\n")

    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        new_lines: list[str] = []
        updated = False
        for line in lines:
            if line.strip().startswith("VIGILOS_PUBLIC_URL="):
                new_lines.append(f"VIGILOS_PUBLIC_URL={url}\n")
                updated = True
            else:
                new_lines.append(line)
        if not updated:
            new_lines.append(f"\nVIGILOS_PUBLIC_URL={url}\n")
        with open(env_path, "w", encoding="utf-8") as f:
            f.writelines(new_lines)
        print("[+] .env actualizado. Reinicie backend y actualice TriggerWare connector.")

    print("\n[ATENCION] Deje esta ventana abierta.\n")
    try:
        with open(log_file, "r", encoding="utf-8", errors="ignore") as f:
            f.seek(0, 2)
            while proc.poll() is None:
                line = f.readline()
                if not line:
                    time.sleep(0.1)
                    continue
                sys.stdout.write(line)
                sys.stdout.flush()
    except KeyboardInterrupt:
        proc.terminate()


def main() -> None:
    token = _load_env_value("CLOUDFLARE_TUNNEL_TOKEN")
    public = _load_env_value("VIGILOS_PUBLIC_URL")
    prefer_named = os.getenv("CLOUDFLARE_TUNNEL_MODE", "").strip().lower() in (
        "named",
        "fixed",
        "stable",
    )

    if token and (prefer_named or (public and "trycloudflare" not in public)):
        _run_named_tunnel(token)
    elif token:
        print("[?] Tiene CLOUDFLARE_TUNNEL_TOKEN y URL trycloudflare en .env.")
        print("    Para URL fija: VIGILOS_PUBLIC_URL=https://vigilos-api.pcdoctor.ai")
        print("    y CLOUDFLARE_TUNNEL_MODE=named")
        print("    Ejecutando tunel nombrado...\n")
        _run_named_tunnel(token)
    else:
        _run_quick_tunnel()


if __name__ == "__main__":
    main()
