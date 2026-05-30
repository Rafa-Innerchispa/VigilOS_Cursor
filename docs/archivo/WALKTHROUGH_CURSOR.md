# Walkthrough — Línea VigilOS_Cursor

Historial de trabajo (equivalente al walkthrough de Antigravity en `VigilOS_Cloud`).

---

## 2026-05-28 — Modo local/nube, sync Supabase, frontend

### Cambios
- Selector inicial **Local / Nube** (`DeployModeGate`) + barra en todas las pantallas (`VigilModeBanner`).
- Réplica bidireccional SQLite ↔ Supabase (`services/db_sync.py`, `POST /api/v1/sync/run`).
- Supabase Cursor: `db.cbkdvwqoszqercmrjygh.supabase.co` vía `REMOTE_DATABASE_URL` en `.env`.
- Frontend: quitado `vite optimize` del script `dev` (causaba fallos).
- Launcher raíz: `iniciar_vigilos_cursor.bat`.
- Bridge puerto **8081** en garita/lobby (antes 8080).

### Usuario debe
- Poner contraseña Supabase en `.env` → `REMOTE_DATABASE_URL=postgresql://postgres:TU_PASS@db.cbkdvwqoszqercmrjygh...`

---

## 2026-05-28 — Arranque, persistencia y guías

### Problema reportado
- El `.bat` no arrancaba bien (rutas con espacios en “Mi unidad”).
- Dudas sobre `.env`, Supabase vs Antigravity, backups e historial.

### Cambios realizados
- Scripts de arranque sin comillas anidadas: `run_backend_cursor.bat`, `run_frontend_cursor.bat`, `run_bridge_cursor.bat`.
- `preparar_entorno_cursor.bat` — crea `.env` y dependencias.
- `verificar_vigilos_cursor.bat` — diagnóstico de puertos y `/health`.
- `backup_vigilos_cursor.bat` — copia `backend/vigilos_cursor.db` a `backups/`.
- `iniciar_vigilos_cursor.bat` — omite Docker si no está instalado; abre navegador.
- `GUIA_PASO_A_PASO.md` — instrucciones para el usuario.
- Frontend: en puerto 5175 fuerza API local si quedó guardada URL de nube en `localStorage`.

### Persistencia (sesiones anteriores)
- BD local: `backend/vigilos_cursor.db` (SQLite).
- Columna `correo_visitante`, pre-registro `estado: esperado`, envío SMTP de invitación.
- Bloqueo de URL Supabase de VigilOS_Cloud en `database.py`.

### Pendiente (requiere acción del usuario)
- [ ] Ejecutar `preparar_entorno_cursor.bat` + `iniciar_vigilos.bat` y confirmar `/health`.
- [ ] Añadir `DATABASE_URL=sqlite:///./vigilos_cursor.db` al `.env` si no está.
- [ ] Supabase **nuevo** solo si despliegan a Cloud Run (`service.cursor.yaml`).
- [ ] `gcloud` login en terminal si quieren deploy desde Cursor.

---

## Commits Git relevantes

Ver: `git log --oneline` en la raíz de `VigilOS_Cursor`.

- `b624c11` — Aislar BD Cursor / bloqueo Supabase Antigravity
- `40bd619` — Repo inicial línea Cursor

---

## Cómo actualizar este archivo

Al cerrar una sesión importante en Cursor, añadir una sección con fecha, problema y archivos tocados.
