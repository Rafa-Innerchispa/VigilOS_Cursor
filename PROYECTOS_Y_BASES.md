# Dos carpetas, dos bases (sin mezclar)

## Resumen para el jurado / operación

| Carpeta en tu PC | Cuenta Supabase | Proyecto | Región | SQLite local |
|------------------|-----------------|----------|--------|--------------|
| **`VigilOS_Cursor`** (hackathon, esta) | pcdoctorgye@gmail.com | `cbkdvwqoszqercmrjygh` | Oregon | `backend/vigilos_cursor.db` |
| **`VigilOS_Cursor - Antigravity`** | rafagye@gmail.com | `rbxfajwntdfluksybdhe` | Virginia | `backend/vigilos_antigravity.db` |

**No comparten nube.** Cada una sincroniza solo con su `REMOTE_DATABASE_URL`.

## Pooler que funciona en Windows

| Proyecto | REMOTE (pooler) |
|----------|-----------------|
| Cursor (cbkd) | `aws-1-us-west-2.pooler.supabase.com` + usuario `postgres.cbkdvwqoszqercmrjygh` |
| Antigravity (rbxf) | `aws-1-us-east-1.pooler.supabase.com` + usuario `postgres.rbxfajwntdfluksybdhe` |

`aws-0-us-west-2` en Antigravity **no conecta** — usar `aws-1`.

## Para el hackathon (recomendado)

Usa **solo `VigilOS_Cursor`** el día de la demo:

1. `iniciar_vigilos_cursor.bat` → http://localhost:5175  
2. Registra 1–2 visitas en garita.  
3. `http://localhost:8001/health` → sync OK.  
4. Jueces: portal BAND en Cloud Run (misma base Oregon si desplegaste con cbkd).

Cierra Antigravity o déjalo apagado para no confundir puertos ni sync.

## Comprobar

```bat
backend\.venv\Scripts\python.exe scripts\probar_supabase.py
```

En Antigravity (otra ventana):

```bat
cd "..\VigilOS_Cursor - Antigravity\backend"
.venv\Scripts\python.exe ..\scripts\probar_supabase.py
```

Cada uno debe mostrar **distinto** `proyecto_ref` y conexión OK.
