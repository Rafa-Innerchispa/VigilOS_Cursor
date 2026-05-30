# BAND + túnel Cloudflare con URL fija

## URL que no cambia (como AntiGravity)

AntiGravity usa **`VIGILOS_PUBLIC_URL=https://vigilos-api.pcdoctor.ai`**: es un **túnel nombrado** en Cloudflare, no `trycloudflare.com` efímero.

### Configuración (una vez)

1. [Cloudflare Zero Trust](https://one.dash.cloudflare.com/) → **Networks** → **Tunnels** → Create tunnel.
2. Copie el **token** → `.env`:
   ```env
   CLOUDFLARE_TUNNEL_TOKEN=eyJh...
   CLOUDFLARE_TUNNEL_MODE=named
   VIGILOS_PUBLIC_URL=https://vigilos-api.pcdoctor.ai
   ```
3. En el túnel: **Public Hostname** → `vigilos-api.pcdoctor.ai` → Service `http://localhost:8001`.
4. DNS: CNAME `vigilos-api` → el túnel (Cloudflare lo guía en el asistente).

### Arranque

```bat
iniciar_vigilos_cursor.bat
scripts\run_cloudflare_named_tunnel.bat
```

Deje la ventana del túnel abierta. **No** hace falta cambiar URL en TriggerWare ni en BAND cada vez.

### URL temporal (solo pruebas)

`scripts\run_cloudflare_api_tunnel.bat` → `trycloudflare.com` → actualiza `.env` pero **cambia** al cerrar.

---

## BAND (LabLab)

| Endpoint | Auth | Lectura |
|----------|------|---------|
| `GET /agent/v1/summary` | Header `X-API-Key` | Métricas + últimas filas (demo jueces) |
| `POST /agent/v1/query` | Header `X-API-Key` | Supabase + respuesta **Gemini** |
| `GET /agent/v1/alerts` | Header `X-API-Key` | Alertas + sync + nota Jira |

### Variables `.env`

```env
BAND_API_KEY=clave_que_te_da_LabLab
BAND_AGENT_UUID=d153a736-baa6-459f-a7a3-948a2eb9b700
BAND_AGENT_HANDLE=@rafagye/ralphi-ia
```

### Ejemplo

```bash
curl -X POST "https://vigilos-api.pcdoctor.ai/agent/v1/query" \
  -H "X-API-Key: SU_CLAVE" \
  -H "Content-Type: application/json" \
  -d '{"question":"visitantes riesgo alto esta semana"}'
```

---

## ¿Rompe TriggerWare?

**No.** Rutas distintas:

- TriggerWare: `/api/v1/triggerware/*`
- BAND: `/agent/v1/*`

Misma persistencia: SQLite local → sync Supabase (`after_mutation_sync`).

---

## Puertos (sin cruce)

| Servicio | Puerto |
|----------|--------|
| API (túnel) | 8001 |
| Garita | 5175 |
| Bridge cámaras | 8081 |
| VigilOS_Cloud móvil | 5173 (otro proyecto) |
