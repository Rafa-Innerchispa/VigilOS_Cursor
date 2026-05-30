# Guía paso a paso — VigilOS_Cursor

Documento para arrancar el sistema, entender `.env`, Supabase y qué hace cada herramienta.

---

## 1. Arrancar el sistema (orden recomendado)

### Primera vez (o si falla el `.bat`)

1. Abre **Explorador de archivos** y ve a:
   `C:\Users\hrlg\Mi unidad (rafagye@gmail.com)\hackaton vigilos\VigilOS_Cursor`
2. Doble clic en:
   `scripts\preparar_entorno_cursor.bat`
   - Crea `.env` si no existe
   - Añade `DATABASE_URL` local si falta
   - Instala Python (`backend\.venv`) y Node (`frontend\node_modules`) si faltan
3. Doble clic en:
   `iniciar_vigilos.bat`  
   (o `scripts\iniciar_vigilos_cursor.bat`)

Se abren **dos ventanas negras** (backend y frontend). Espera ~10 s.

4. Se abrirá el navegador en: **http://localhost:5175**

**Solo use estos archivos en la raíz de `VigilOS_Cursor`:**

| Archivo | Acción |
|---------|--------|
| `iniciar_vigilos_cursor.bat` | Encender todo |
| `reiniciar_vigilos_cursor.bat` | Apagar y volver a encender |
| `apagar_vigilos_cursor.bat` | Apagar todo |

No existe ya `iniciar_vigilos.bat` (se eliminó para evitar confusiones).
5. En el login, pulsa el botón **API Local (8001)** — no uses “Nube” para desarrollo en tu PC.

### Si algo falla

Ejecuta: `scripts\verificar_vigilos_cursor.bat`  
Debe decir si faltan `.env`, `venv`, puertos ocupados o si el backend responde.

### Detener todo

`scripts\detener_vigilos_cursor.bat`

---

## 2. Qué es el archivo `.env` (y dónde está)

| Pregunta | Respuesta |
|----------|-----------|
| **¿Dónde?** | Raíz del proyecto: `VigilOS_Cursor\.env` |
| **¿Para qué?** | Claves API, correo SMTP, URL de base de datos |
| **¿Se sube a Git?** | **No** (está en `.gitignore`) |
| **Plantilla** | Copia de `.env.cursor.example` |

### Líneas importantes para ti ahora

```env
# Base de datos LOCAL (no necesitas Supabase en tu PC)
DATABASE_URL=sqlite:///./vigilos_cursor.db

# Correo (invitaciones QR y recuperación de contraseña)
SMTP_HOST=...
SMTP_PORT=465
SMTP_USER=...
SMTP_PASS=...
SMTP_FROM=...

# APIs (opcional en local; sin ellas algunas funciones IA fallan)
GEMINI_API_KEY=...
OPENAI_API_KEY=...
BRIGHT_DATA_TOKEN=...
```

**Tu archivo `.env` ya tiene SMTP configurado.** No hace falta Supabase para trabajar en local: los datos quedan en:

`VigilOS_Cursor\backend\vigilos_cursor.db`

---

## 3. Copias de seguridad (backup)

No es automático al cerrar Windows; tú lanzas el backup cuando quieras:

1. Con el backend **cerrado** (recomendado) o en uso (copia igual, riesgo mínimo en SQLite)
2. Doble clic: `scripts\backup_vigilos_cursor.bat`
3. Se guarda en: `VigilOS_Cursor\backups\vigilos_cursor_AAAAMMDD_HHMMSS.db`

Puedes copiar esa carpeta `backups` a Google Drive o un USB.

---

## 4. Supabase: qué es y qué necesitas hacer tú

### Aclaración importante

| Nombre | Qué es en realidad |
|--------|---------------------|
| **Antigravity** | IDE / herramienta de desarrollo (como Cursor), **no** es la base de datos |
| **Supabase** | Servicio en la web (supabase.com) = PostgreSQL en la nube |
| **VigilOS_Cloud** | Proyecto que ya usa **un** Supabase (el de Antigravity) |
| **VigilOS_Cursor** | Debe usar **otro** Supabase **solo si** despliegas a Google Cloud |

### En tu PC (desarrollo diario)

**No necesitas crear Supabase.**  
Usa SQLite local (`vigilos_cursor.db`). Eso ya está configurado si tienes `DATABASE_URL=sqlite:///./vigilos_cursor.db` en `.env`.

### Solo si quieres la misma app en internet (Cloud Run)

Tú debes crear un proyecto **nuevo** en Supabase (Cursor no puede crearlo solo sin tu cuenta):

1. Entra en https://supabase.com → **New project**
2. Nombre sugerido: `vigilos-cursor` (o `vigilos-hackathon-cursor`)
3. Región: la más cercana (ej. `South America`)
4. Guarda la contraseña de `postgres`
5. En el panel: **Project Settings → Database → Connection string → URI**
6. Copia la URL que se parece a:
   `postgresql://postgres.[ref]:[PASSWORD]@db.xxxxx.supabase.co:5432/postgres`
7. Pégala en **dos sitios**:
   - `VigilOS_Cursor\.env` → línea `DATABASE_URL=...` (solo para pruebas de nube)
   - `VigilOS_Cursor\backend\service.cursor.yaml` → variable `DATABASE_URL` (para deploy)

**No uses** la URL del proyecto `db.rbxfajwntdfluksybdhe.supabase.co` (esa es de VigilOS_Cloud / Antigravity). El backend Cursor **bloquea** esa URL a propósito.

### ¿Puedo crear Supabase desde Cursor automáticamente?

**No** con los conectores actuales de tu sesión: no hay integración Supabase activa.  
Tú creas el proyecto en la web y me pasas solo la **nueva** URL (sin publicar la contraseña en chats públicos; puedes decir “ya la puse en `.env`”).

---

## 5. Cursor vs Antigravity vs Google Cloud

| Acción | Cursor (este agente) | Antigravity |
|--------|----------------------|-------------|
| Editar código en `VigilOS_Cursor` | Sí | Sí (en `VigilOS_Cloud`) |
| Ejecutar `.bat` en tu PC | Sí (si el terminal tiene acceso) | Igual en tu PC |
| Crear proyecto Supabase | **No** (necesita tu cuenta web) | **No** |
| Deploy Cloud Run | Solo si **tú** tienes `gcloud` instalado y logueado en la terminal | Igual |
| Ver secretos de tu cuenta Google | **No** sin que ejecutes login | **No** |

**Antigravity “dentro de Google Cloud”** no da acceso mágico a tu proyecto GCP: igual hace falta `gcloud auth login`, permisos IAM y facturación.

### Qué puedo hacer yo desde aquí si tú configuras

1. Preparar `service.cursor.yaml` y Docker para Cloud Run  
2. Decirte los comandos exactos de `gcloud`  
3. Probar `http://localhost:8001/health` en tu máquina  
4. No puedo: abrir tu consola GCP, crear Supabase, ni leer contraseñas que no estén en archivos locales

---

## 6. Historial de desarrollo (como el walkthrough de Antigravity)

| Archivo | Contenido |
|---------|-----------|
| `WALKTHROUGH_CURSOR.md` | Diario de cambios de la línea Cursor |
| `GUIA_PASO_A_PASO.md` | Este documento |
| `README_CURSOR.md` | Resumen técnico y puertos |
| Git (`git log`) | Commits con mensajes de cada cambio |

Antigravity guarda notas en archivos tipo `walkthrough.md`; en Cursor usamos **`WALKTHROUGH_CURSOR.md`** actualizado en cada sesión importante.

---

## 7. Checklist rápido “no me funciona”

- [ ] ¿Corriste `preparar_entorno_cursor.bat`?
- [ ] ¿Ves ventana “Backend” sin error rojo?
- [ ] ¿http://localhost:8001/health muestra `"status":"ok"`?
- [ ] ¿Frontend en http://localhost:5175?
- [ ] ¿En login elegiste **API Local (8001)**?
- [ ] ¿`detener_vigilos_cursor.bat` y volver a iniciar si el puerto estaba ocupado?
- [ ] Docker falla → **normal**; bridge es opcional

---

## 8. URLs de referencia

| Servicio | URL local Cursor |
|----------|------------------|
| Frontend | http://localhost:5175 |
| Backend API | http://localhost:8001 |
| Health | http://localhost:8001/health |
| VigilOS_Cloud (otra línea) | http://localhost:5173 / 8000 |
