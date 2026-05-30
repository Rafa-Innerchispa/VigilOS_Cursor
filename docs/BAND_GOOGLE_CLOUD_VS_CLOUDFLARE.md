# BAND + Google Cloud vs Cloudflare (sin confusión)

## Resumen en una frase

| Qué buscas | Dónde está | ¿API key / token? |
|------------|------------|-------------------|
| **Gemini** (fotos en garita) | `.env` → `GEMINI_API_KEY` | Clave Google AI Studio — **ya la tienes** |
| **Datos en nube** (visitas/alertas) | **Supabase** → `REMOTE_DATABASE_URL` | Contraseña Supabase en la URL |
| **Backend en Google Cloud** | **Cloud Run** | URL pública, no es una “API key” |
| **Cloudflare** | Solo si quieres publicar **tu PC local** | `CLOUDFLARE_TUNNEL_TOKEN` (no es como Gemini) |

**Los jueces BAND NO necesitan Cloudflare** si usan el backend en **Cloud Run**.

---

## Tu backend en Google Cloud (ya existe)

Proyecto GCP: `gen-lang-client-0762917046`  
Servicio: **`vigilos-backend`**  
URL actual:

**https://vigilos-backend-mpatabmcba-uc.a.run.app**

- Tiene FastAPI (`/docs`, `/health`).
- Es la línea **VigilOS Cloud** (versión antigua en nube).
- **Aún NO tiene** rutas `/agent/v1/*` (BAND) — hay que **volver a desplegar** el código de VigilOS_Cursor.

Prueba en navegador:  
`https://vigilos-backend-mpatabmcba-uc.a.run.app/docs`

---

## Cómo deben conectarse los jueces (lo que pediste)

```
Jueces (internet)
    → URL pública del backend (Cloud Run)
    → Header X-API-Key: BAND_API_KEY
    → /agent/v1/summary o /agent/v1/query
    → El backend lee Supabase (nube)
    → Gemini redacta la respuesta (clave en el servidor)
```

**No** se conectan a tu garita `:5175` ni al bridge de cámaras.

**Gemini** sigue en el servidor (Cloud Run o PC); los jueces no pegan la clave de Gemini.

---

## Cloudflare: qué es y cuándo lo necesitas

`CLOUDFLARE_TUNNEL_TOKEN` **solo** sirve para ejecutar en **tu PC**:

`cloudflared tunnel run --token ...` → publica `localhost:8001` como `https://vigilos-api.pcdoctor.ai`

- **No** es el backend de Google Cloud.
- **No** es una API key de Gemini.
- En AntiGravity también estaba **vacío** en `.env`; la URL fija puede funcionar si el túnel corre en otro equipo o como servicio Windows.

### Dónde ver el token (si lo necesitas para tu PC)

1. https://one.dash.cloudflare.com/
2. Cuenta donde está el dominio `pcdoctor.ai`
3. **Networks** → **Connectors** → **Cloudflare Tunnels**
4. Abre el túnel (ej. vigilos)
5. **Configure** / **Install connector** → comando:
   `cloudflared tunnel run --token eyJ...`
6. Copia solo la parte después de `--token` → `.env` línea `CLOUDFLARE_TUNNEL_TOKEN=`

**“Reiniciar token”** = clave nueva del conector; **no borra** el túnel ni `vigilos-api.pcdoctor.ai`. Solo invalida el token viejo.

Si los jueces usan **Cloud Run**, puedes **ignorar Cloudflare** por completo.

---

## Qué poner en `.env` para BAND + Google Cloud

```env
# URL que darás a LabLab/jueces (Cloud Run, sin Cloudflare):
VIGILOS_PUBLIC_URL=https://vigilos-backend-mpatabmcba-uc.a.run.app

BAND_API_KEY=tu_clave_para_jueces
BAND_AGENT_UUID=d153a736-baa6-459f-a7a3-948a2eb9b700
BAND_AGENT_HANDLE=@rafagye/ralphi-ia

# Datos en nube (ya lo tienes):
REMOTE_DATABASE_URL=postgresql://postgres:...@db.cbkdvwqoszqercmrjygh.supabase.co:5432/postgres

# Gemini — ya funciona en garita; mismo valor en deploy Cloud Run:
GEMINI_API_KEY=...
```

`CLOUDFLARE_TUNNEL_TOKEN` → déjalo vacío si usas solo Cloud Run.

---

## Desplegar BAND a Cloud Run (una vez)

Desde PC con `gcloud` logueado:

```bat
cd "ruta\VigilOS_Cursor\backend"
gcloud run deploy vigilos-backend ^
  --source . ^
  --region us-central1 ^
  --project gen-lang-client-0762917046 ^
  --port 8001 ^
  --allow-unauthenticated
```

En la consola GCP, en el servicio, añade variables de entorno: `BAND_API_KEY`, `GEMINI_API_KEY`, `REMOTE_DATABASE_URL`, etc. (o usa `service.cursor.yaml` actualizado).

Tras deploy, comprueba:

`https://vigilos-backend-mpatabmcba-uc.a.run.app/agent/v1/summary`  
con header `X-API-Key` → debe responder **200**, no 404.

---

## Qué pueden consultar los jueces (después del deploy)

| Ruta | Contenido |
|------|-----------|
| `GET /agent/v1/summary` | Métricas + últimas visitas/alertas (Supabase) |
| `POST /agent/v1/query` | Pregunta en español + respuesta Gemini con datos reales |
| `GET /agent/v1/alerts` | Lista de alertas + sync |

Ejemplo URL para entregar:

`https://vigilos-backend-mpatabmcba-uc.a.run.app/agent/v1/summary`

---

## Cámaras y garita

Siguen **solo en local** (`localhost:5175`, bridge `8081`).  
Eso **no depende** de Cloudflare ni de Cloud Run. Por eso “antes funcionaba sin esa API”.
