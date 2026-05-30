# Cómo obtener la API key de Gemini (Google)

Google **no** muestra la clave en “reiniciar” del proyecto antiguo de la misma forma. Usa **Google AI Studio**:

## Pasos (2025–2026)

1. Abre en el navegador: **https://aistudio.google.com/apikey**  
   (también: https://aistudio.google.com → menú **Get API key** / **Obtener clave de API**)

2. Inicia sesión con la cuenta de Google que quieras usar (Gmail).

3. Pulsa **Create API key** / **Crear clave de API**:
   - Puedes elegir un proyecto de Google Cloud existente o **Create new project**.

4. Copia la clave (empieza suele por `AIza...`). **Solo se muestra completa al crearla.**

5. Pégala en **VigilOS_Cursor/.env** (raíz del proyecto):

   ```env
   GEMINI_API_KEY=AIzaSy................................
   ```

6. **Reinicia** el backend: cierra y vuelve a ejecutar `iniciar_vigilos_cursor.bat`.

## Si “reiniciaste” y no ves la clave

- **Reiniciar / rotar** invalida la clave anterior; debes **crear una clave nueva** en AI Studio (paso 3).
- La clave **no** aparece en Cloud Console → APIs como texto; está en **AI Studio → API keys**.

## Comprobar que VigilOS la lee

```bat
cd backend
set PYTHONPATH=src
..\.venv\Scripts\python.exe -c "import os; from dotenv import load_dotenv; load_dotenv('..\.env'); print('GEMINI:', bool(os.getenv('GEMINI_API_KEY')))"
```

O con backend encendido y `BAND_API_KEY` configurada:

```bash
curl -s "http://localhost:8001/agent/v1/summary" -H "X-API-Key: TU_BAND_KEY"
```

Debe salir `"gemini_configurado": true`.

## AIML (alternativa del hackathon)

Si prefieres el gateway del evento, usa `AIML_API_KEY` en `.env` (aimlapi.com).  
El agente BAND usa **primero** `GEMINI_API_KEY` directo; si falla, prueba AIML.

## No confundir

| Servicio | Para qué |
|----------|----------|
| **Gemini API key** | IA que redacta respuestas del agente |
| **Supabase** (`REMOTE_DATABASE_URL`) | Datos de visitas/alertas en la nube |
| **BAND_API_KEY** | Que los jueces puedan llamar `/agent/v1/*` |
| **Cloudflare** | URL pública hacia tu PC |
