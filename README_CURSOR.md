# VigilOS_Cursor — Línea de desarrollo independiente

Esta carpeta es la **única** que debe abrirse en Cursor.  
`VigilOS_Cloud` queda para Antigravity (puertos 8000 / 5173 / 8080).

## Bases de datos (separadas — obligatorio)

| Línea | Cuenta | Supabase | Uso |
|-------|--------|----------|-----|
| **VigilOS_Cursor** (este repo) | pcdoctorgye@gmail.com | `cbkdvwqoszqercmrjygh` (Oregon) | Dev + réplica nube |
| **VigilOS_Cursor** local | — | `backend/vigilos_cursor.db` | SQLite en tu PC |
| **VigilOS_Cloud** (producción) | rafagye@gmail.com | `rbxfajwntdfluksybdhe` (Virginia) | **Bloqueada** desde Cursor |

Detalle: `docs/SUPABASE_VIGILOS_CURSOR.md`

El backend **rechaza arrancar** si `DATABASE_URL` apunta al host de Antigravity.

- Local: `DATABASE_URL=sqlite:///./vigilos_cursor.db` → archivo **`backend/vigilos_cursor.db`** (persistente entre reinicios)
- Usuarios, visitas, correos de visitantes e historial quedan en ese archivo (no se borra al cerrar el backend)
- Haz copia de seguridad de `backend/vigilos_cursor.db` si quieres conservar tus datos de prueba
- Cloud Cursor: `gcloud run services replace backend/service.cursor.yaml`
- **Nunca** reutilizar la URL de Supabase de `VigilOS_Cloud`.

### Persistencia local (tu propia BD)

| Dato | Dónde se guarda |
|------|------------------|
| Usuarios / login / roles | Tabla `usuarios` en `vigilos_cursor.db` |
| Visitas, pre-registros, garita | Tabla `visitas` |
| Acompañantes | Tabla `acompanantes` |
| Correo del visitante (invitación) | Columna `correo_visitante` en `visitas` |
| Envío del QR por email | SMTP en `.env` (el registro en BD ya existe aunque falle el correo) |

Los tokens de recuperación de contraseña son temporales en memoria; el usuario y su email sí están en la BD.

## Flujo operativo (QR)

```text
1. Residente / Recepción  →  crea pre-registro (estado: esperado) + QR por email
2. Lobby peatonal         →  recopila datos, cámaras, historial, riesgo
3. Garita vehicular       →  escanea QR, verifica placa/color/ocupantes, aprueba ingreso
```

| Rol en app | Pantalla | Función |
|------------|----------|---------|
| `residente` | ResidentPortal | Genera invitación + QR |
| `guardia_lobby_*` | GuardianScreen | Recopilación completa en lobby |
| `guardia_garita_*` | LobbyScreen | Validación QR + ingreso vehicular |
| `admin` | AdminDashboard | Usuarios, aprobaciones, simulador de roles |

## Puertos

| Servicio | Puerto |
|----------|--------|
| Backend | **8001** |
| Frontend | **5175** |
| Bridge | **8081** |

## Arranque (doble clic en la raíz del proyecto)

| Archivo | Acción |
|---------|--------|
| **`iniciar_vigilos_cursor.bat`** | Enciende backend + frontend (+ bridge Docker si hay) y abre http://localhost:5175 |
| **`reiniciar_vigilos_cursor.bat`** | Apaga y vuelve a iniciar (útil si algo quedó colgado) |
| **`apagar_vigilos_cursor.bat`** | Apaga todo |

Primera vez o error de dependencias:

```bat
scripts\preparar_entorno_cursor.bat
```

Si mezcló con la línea Cloud (puertos 8000/5173), libere también:

```bat
scripts\detener_vigilos_cursor.bat --todo
```

Ver estado: `scripts\verificar_vigilos_cursor.bat`

## Arranque automático al encender Windows

```powershell
powershell -ExecutionPolicy Bypass -File scripts\instalar_arranque_automatico.ps1
```

## Git

```bash
git status
git add .
git commit -m "tu mensaje"
```

No commitear `.env` (está en `.gitignore`).
