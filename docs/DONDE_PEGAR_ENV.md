# Dónde van las claves (solo VigilOS_Cursor)

**Un solo archivo:** `VigilOS_Cursor/.env` (raíz del proyecto, junto a `iniciar_vigilos_cursor.bat`).

El backend lo carga al arrancar (`bootstrap_env.py`). No uses `.env` de VigilOS_Cloud (obsoleto).

## Sincronizar desde AntiGravity

Si actualizas claves en la carpeta AntiGravity:

```bat
cd backend
set PYTHONPATH=src
..\.venv\Scripts\python.exe ..\scripts\sync_env_desde_antigravity.py
```

Copia todo desde `VigilOS_Cursor - Antigravity\.env` y **conserva** `BAND_API_KEY` si ya la pegaste en Cursor.

## Qué debes pegar tú (si falta)

| Variable | Dónde obtenerla |
|----------|-----------------|
| `BAND_API_KEY` | LabLab / red BAND |
| `CLOUDFLARE_TUNNEL_TOKEN` | **Opcional** — solo túnel a tu PC. **No** hace falta si jueces usan Cloud Run |
| `VIGILOS_PUBLIC_URL` | Cloud Run: `https://vigilos-backend-mpatabmcba-uc.a.run.app` (ver doc BAND_GOOGLE_CLOUD) |
| `JIRA_API_TOKEN` | Atlassian → API tokens (opcional si Jira va solo por TriggerWare) |

El resto ya viene del `.env` de AntiGravity (TriggerWare, Supabase, AIML, Bright Data, Speechmatics, etc.).

## URL pública fija

```env
VIGILOS_PUBLIC_URL=https://vigilos-api.pcdoctor.ai
CLOUDFLARE_TUNNEL_MODE=named
```

Arranque del túnel: `scripts\run_cloudflare_named_tunnel.bat` (dejar ventana abierta).

## BAND (ya en .env salvo la clave)

```env
BAND_API_KEY=pegue_aqui_su_clave
BAND_AGENT_UUID=d153a736-baa6-459f-a7a3-948a2eb9b700
BAND_AGENT_HANDLE=@rafagye/ralphi-ia
```

Tras pegar `BAND_API_KEY`, reinicie el backend (`iniciar_vigilos_cursor.bat`).

## Comprobar

```bat
cd backend
set PYTHONPATH=src
..\.venv\Scripts\python.exe validar_sistema.py
```
