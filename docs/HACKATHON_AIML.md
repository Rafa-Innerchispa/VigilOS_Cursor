# Hackathon — AI/ML API como capa de inteligencia

## Criterio del reto

**Best Use of AI/ML API** = las inferencias (razonamiento, multimodal, automatización) pasan por  
`https://api.aimlapi.com/v1` con `AIML_API_KEY`.

No puntúa llamar `generativelanguage.googleapis.com` ni `api.openai.com` directo.

## Qué hace VigilOS

`POST /api/v1/hackathon/analisis-completo`

0. **Orquestador** (modelo en AIML API, ej. Claude) → JSON con qué modelos usar  
1. **Visión** (modelo elegido, ej. `google/gemini-2.0-flash` vía AIML)  
2. **Investigación** (modelo elegido + Bright Data tools vía AIML)  
3. **Decisión** (modelo elegido, ej. `gpt-4o` vía AIML) → Risk Card  

La respuesta incluye `plan_orquestacion` para mostrar al jurado que **AIML decidió** el pipeline.

## .env

```env
AIML_API_KEY=tu_key_de_aimlapi.com
INTELLIGENCE_VIA_AIML=auto
REMOTE_DATABASE_URL=postgresql://postgres.cbkdvwqoszqercmrjygh:TU_CLAVE%40@aws-1-us-west-2.pooler.supabase.com:5432/postgres
```

Con `INTELLIGENCE_VIA_AIML=auto` y `AIML_API_KEY` configurada:

- OCR, match facial, análisis visual y snapshots → **Gemini vía AIML** (`google/gemini-2.0-flash`)
- Reporte del guardia (risk narrative) → **GPT-4o vía AIML**
- Bright Data sigue igual (no es LLM)
- Endpoint hackathon → orquestador + 3 fases (todo AIML)

Verifica en `/health` → `services.inteligencia.gateway` = `https://api.aimlapi.com/v1`

Para volver a APIs directas: `INTELLIGENCE_VIA_AIML=false` y usa `GEMINI_API_KEY` + `OPENAI_API_KEY`.

## Probar key

```bat
cd backend
set PYTHONPATH=src
..\.venv\Scripts\python.exe test_aiml.py
```

## UI

Garita peatonal → botón **「Demo hackathon: análisis AI/ML API」** (encima de registrar ingreso).

## Cámaras

`GET /api/v1/hardware/snapshots` — proxy al bridge (frontend ya lo usa).

Bridge: `scripts\run_bridge_cursor.bat` o arranque silencioso con `iniciar_vigilos_cursor.bat`.

## Créditos AIML (saldo bajo)

| Acción | Llamadas aprox. |
|--------|-----------------|
| Registrar ingreso normal (con fotos) | 3–5 multimodal + 1 texto |
| Botón demo hackathon | 2–4 multimodal + 1–2 texto (+ orquestador si `AIML_CREDITS_SAVER=false`) |
| Bright Data / scrapers | **No** consumen AIML |
| Conectar solo con `AIML_API_KEY` en `.env` | **Cero** hasta que registres visitas o pulses demo |

Con `AIML_CREDITS_SAVER=true` (por defecto):

- No se llama al orquestador en hackathon (plan fijo).
- Se omite investigación Claude si hay empresa.
- Reporte guardia con menos tokens.

Para la presentación al jurado con **3 modelos visibles**: `AIML_CREDITS_SAVER=false` solo durante la demo, luego vuelve a `true`.

## Diagnóstico

```http
GET http://localhost:8001/api/v1/sistema/diagnostico
POST http://localhost:8001/api/v1/sistema/sync-supabase
```

O ejecuta `scripts\verificar_vigilos_cursor.bat` con el backend encendido.
