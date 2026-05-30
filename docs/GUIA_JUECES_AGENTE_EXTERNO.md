# Guía para jueces — probar el agente desde fuera

## Cómo se conectan (no es local en su PC)

Los jueces **no** abren `localhost:5175` ni el bridge de cámaras.

| Quién | Dónde entra |
|-------|-------------|
| Garita / operador | `http://localhost:5175` + cámaras `localhost:8081` (solo tu red) |
| Jueces / BAND | `https://vigilos-api.pcdoctor.ai` (o la URL del túnel) → API puerto **8001** |

Necesitas en el día del hackathon:

1. `iniciar_vigilos_cursor.bat` (backend en 8001)
2. Túnel abierto: `scripts\run_cloudflare_named_tunnel.bat` **o** `run_cloudflare_api_tunnel.bat`
3. `.env` con `BAND_API_KEY` y datos sincronizados a Supabase

**Tu PC debe estar encendido** con backend + túnel: la URL pública solo reenvía a tu `127.0.0.1:8001`.

---

## ¿Leen la nube o tu PC?

Los endpoints BAND **leen primero Supabase** (réplica en la nube). Si Supabase no responde, usan SQLite local.

- **No** es la “nube de Gemini”.
- **Gemini** (`GEMINI_API_KEY` / `AIML_API_KEY`) sirve para **análisis en garita** (fotos, riesgo, visión). Los jueces no llaman a Gemini directamente.
- Lo que ven los jueces son **datos ya guardados**: visitas, alertas, scores, sync.

Flujo de datos:

```
Garita captura → SQLite (inmediato) → sync → Supabase
Jueces → HTTPS → API VigilOS → consulta Supabase (prioridad)
```

---

## Qué pueden consultar hoy

### `GET /agent/v1/alerts` (con `X-API-Key`)

- Lista de **alertas de seguridad** (`security_alerts`)
- Visitante, empresa, cédula, placa, score, nivel de riesgo, justificación
- Estado de **sincronización** con la nube
- Nota sobre **Jira** (tickets vía TriggerWare, no creación directa desde aquí)

### `GET /agent/v1/summary` (recomendado para demo)

Panel con métricas, últimas visitas/alertas, fuente `cloud` o `local`, y preguntas de ejemplo.

### `POST /agent/v1/query` (JSON `{"question": "..."}`)

Lee **Supabase primero**, arma contexto y responde con **Gemini** (texto profesional en español). Si no hay `GEMINI_API_KEY`, usa búsqueda en BD.

Ejemplos de pregunta:

- “riesgo alto”
- nombre de visitante o empresa
- placa, cédula (si aparecen en registros)

Devuelve resumen + filas coincidentes. **No** es un chat Gemini completo todavía; es consulta sobre **tu base replicada**.

---

## Credenciales para entregar a jueces

Comparte solo esto (no el `.env` completo):

| Dato | Ejemplo |
|------|---------|
| URL base | `https://vigilos-api.pcdoctor.ai` |
| Clave | valor de `BAND_API_KEY` en tu `.env` |
| Header | `X-API-Key: <clave>` |

### Ejemplo curl — alertas

```bash
curl -s "https://vigilos-api.pcdoctor.ai/agent/v1/alerts?limit=20" \
  -H "X-API-Key: CLAVE_PARA_JUECES"
```

### Ejemplo curl — pregunta

```bash
curl -s -X POST "https://vigilos-api.pcdoctor.ai/agent/v1/query" \
  -H "X-API-Key: CLAVE_PARA_JUECES" \
  -H "Content-Type: application/json" \
  -d "{\"question\":\"visitantes con riesgo alto esta semana\"}"
```

### Comprobar que la API está viva

```bash
curl -s "https://vigilos-api.pcdoctor.ai/health"
```

---

## Gemini / AIML en `.env`

| Variable | Para qué |
|----------|----------|
| `GEMINI_API_KEY` | Fallback IA directo (visión, análisis en garita) |
| `AIML_API_KEY` | Gateway hackathon (recomendado si usas AIML) |

Reiniciar la key de Gemini **no borra** visitas ni Supabase. Solo afecta **nuevos** análisis con IA en la garita hasta que pegues la key nueva y reinicies el backend.

Para jueces externos lo crítico es:

1. `BAND_API_KEY`
2. Túnel + `VIGILOS_PUBLIC_URL`
3. `REMOTE_DATABASE_URL` (Supabase) y botón **Sincronizar** o visitas de demo en garita

---

## Checklist antes de que entren los jueces

- [ ] `BAND_API_KEY` en `.env` y reinicio de backend
- [ ] Túnel corriendo; `/health` responde por URL pública
- [ ] Supabase OK (`validar_sistema.py`)
- [ ] Al menos una alerta o visita de prueba (garita → Probar TriggerWare o flujo normal)
- [ ] Entregar URL + `X-API-Key` a los jueces (LabLab/BAND)
