# Probar BAND (no sale error de API Key en el navegador)

## Por qué el navegador dice "X-API-Key inválida"

Si abres solo:

`https://vigilos-backend-mpatabmcba-uc.a.run.app/agent/v1/summary`

el navegador **no envía** el header `X-API-Key`. La API responde 401 — es normal.

La clave **sí está** en Google Cloud (misma que tu `.env` local `band_a_...`).

## Cómo probar bien

### Opción 1 — PowerShell (copiar y pegar)

```powershell
$key = "PEGUE_AQUI_SU_BAND_API_KEY_DEL_ENV"
curl.exe -H "X-API-Key: $key" "https://vigilos-backend-mpatabmcba-uc.a.run.app/agent/v1/summary"
```

### Opción 2 — Postman / Insomnia

- GET `https://vigilos-backend-mpatabmcba-uc.a.run.app/agent/v1/summary`
- Header: `X-API-Key` = valor de `BAND_API_KEY` en `.env`

### Sin clave (solo comprobar que el servidor vive)

- https://vigilos-backend-mpatabmcba-uc.a.run.app/
- https://vigilos-backend-mpatabmcba-uc.a.run.app/docs
- https://vigilos-backend-mpatabmcba-uc.a.run.app/health

## Datos (visitas, dentro, pendientes)

Cloud Run ahora usa el **mismo Supabase Cursor** que tu `.env`:

`REMOTE_DATABASE_URL` → `db.cbkdvwqoszqercmrjygh.supabase.co`

Antes usaba otro proyecto (`rbxfajwntdfluksybdhe`) — por eso salía todo en 0.

En garita: tras registrar visitas, pulsa **Sincronizar** (modo nube) para subir SQLite → Supabase.
