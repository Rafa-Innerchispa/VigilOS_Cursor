# VigilOS — Guía simple (3 pasos)

## Qué es cada cosa

| Pieza | Para qué |
|-------|----------|
| **Garita en tu PC** (`iniciar_vigilos_cursor.bat`) | Cámaras, fotos, Gemini, registrar visitas |
| **SQLite** (`backend/vigilos_cursor.db`) | Guarda todo en tu PC al instante |
| **Supabase** | Copia en la nube (para jueces / BAND) |
| **Google Cloud Run** | API pública para jueces |
| **BAND_API_KEY** | Contraseña para que jueces llamen la API |
| **Cloudflare** | Opcional; **no** hace falta si usas Cloud Run |

## Los 2 pasos del día del hackathon

### 1) Encender garita

Doble clic: **`iniciar_vigilos_cursor.bat`**

La réplica a Supabase es **automática**:
- Al guardar una visita (~3 s después)
- Cada **60 s** mientras el backend esté encendido
- La barra superior muestra *Réplica automática local ↔ Supabase*

(Necesita internet y `REMOTE_DATABASE_URL` en `.env`.)

### 2) Probar / mostrar a jueces

Abra en el navegador:

**https://vigilos-backend-mpatabmcba-uc.a.run.app/agent/v1/portal**

- **Login con correo y contraseña** (usuario VigilOS aprobado, rol `admin`, `juez` o `evaluador`)
- Sin pegar API key en pantalla
- Informe auto-actualizado cada **45 s** + **Imprimir / PDF**

**Cloud Run + Supabase:** en GCP las variables `DATABASE_URL` y `REMOTE_DATABASE_URL` deben usar el **pooler**  
`aws-1-us-west-2.pooler.supabase.com` y usuario `postgres.cbkdvwqoszqercmrjygh` (no `db.*.supabase.co` directo).

**Importante:** el portal lee **Supabase (nube)**, no el SQLite de tu PC.  
La garita **no tiene que estar abierta** para que un director vea datos *ya replicados*, pero **sí** hace falta haber encendido la garita al menos una vez con internet para copiar usuarios y visitas. Si el login “no hace nada”, encienda `iniciar_vigilos_cursor.bat` 1–2 min y use el **mismo correo/contraseña** de la garita (ej. `rafagye@gmail.com`).

### Crear cuenta para jueces

En garita (modo admin): registre un usuario y asígnelo rol **evaluador** o use su **admin** existente.  
Variables opcionales en `.env`: `BAND_JUDGE_ROLES=admin,juez,evaluador`

La `BAND_API_KEY` queda solo para integraciones técnicas (LabLab), no para el portal.

## URLs útiles

| URL | Uso |
|-----|-----|
| http://localhost:5175 | Garita (solo tu PC) |
| https://vigilos-backend-mpatabmcba-uc.a.run.app/agent/v1/portal | Panel BAND (jueces) |
| https://vigilos-backend-mpatabmcba-uc.a.run.app/docs | API técnica |

## Errores comunes

**"X-API-Key inválida"** en el navegador al abrir `/summary` directo  
→ Use `/agent/v1/portal` o el script de sincronizar.

**Todo en 0 en el resumen**  
→ Deje el backend encendido 1 minuto tras registrar visitas, o pulse **Sincronizar BD** en la barra.  
→ Abra `http://localhost:8001/health` y mire `sync.last_sync` y `sync.last_error`.

**Gemini**  
→ Ya está en `.env`; no es lo mismo que BAND ni Cloudflare.
