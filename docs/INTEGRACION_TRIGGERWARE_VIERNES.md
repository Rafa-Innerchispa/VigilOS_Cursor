# Integración TriggerWare — plan para el viernes

## Qué usa Cloudflare hoy (sin mezclar proyectos)

| Proyecto | Cloudflare | Para qué |
|----------|------------|----------|
| **VigilOS_Cloud** (Antigravity) | Sí, al iniciar | Túnel al **frontend :5173** → celular y permisos de cámara QR |
| **VigilOS_Cursor** (hackathon) | **No automático** | Garita local :5175 / API :8001 / cámaras :8081 |
| **Cámaras Hikvision** | **No** | Bridge **:8081** solo en tu red Wi‑Fi/LAN |

`cloudflared` instalado en tu PC no significa que VigilOS_Cursor lo use hasta que ejecutes el script de API.

## Supabase vs TriggerWare

- **Supabase** = tu BD en la nube; VigilOS copia visitas/alertas si `REMOTE_DATABASE_URL` está bien.
- **TriggerWare** = otro servicio; **no entra solo** a Supabase porque no hay conector Postgres en tu catálogo.
- Para el hackathon: **custom connector HTTP** → tu API pública **o** preguntar al sponsor.

## Pasos (viernes)

1. `iniciar_vigilos_cursor.bat` — todo local como siempre.
2. `scripts\run_cloudflare_api_tunnel.bat` — **autotunnel.py** detecta la URL y actualiza `.env`:
   ```env
   VIGILOS_PUBLIC_URL=https://tu-url.trycloudflare.com
   ```
3. Reinicia backend.
4. TriggerWare → custom connector → **misma URL** en `base_url` → path `/api/v1/triggerware/security-alerts`
5. Trigger `alertas_criticas_vigilos` (o `POST /triggerware/crear-trigger-ejemplo` con query orientada al conector).
6. Garita → **Probar** + **Sincronizar** (debe mostrar pasos ✅ en violeta).

## Puertos (no mezclar con VigilOS_Cloud / Antigravity móvil)

| Servicio | VigilOS_Cursor | VigilOS_Cloud |
|----------|----------------|---------------|
| Backend API | **8001** | otro |
| Frontend garita | **5175** | **5173** (+ túnel QR móvil) |
| Bridge cámaras | **8081** LAN | — |
| Túnel TriggerWare | solo **8001** | no usar el de :5173 para TriggerWare |

Validar: `cd backend && python validar_sistema.py`

## Comprobar en VigilOS

`GET http://localhost:8001/api/v1/triggerware/estado`
