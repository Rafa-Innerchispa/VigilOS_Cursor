# Supabase en VigilOS_Cursor (solo este proyecto)

## Dos bases separadas (decisión del equipo)

| Línea | Cuenta | Proyecto | Región | Uso |
|-------|--------|----------|--------|-----|
| **VigilOS_Cursor** (este repo) | pcdoctorgye@gmail.com | `cbkdvwqoszqercmrjygh` | Oregon (us-west-2) | Desarrollo y pruebas en tu PC |
| **VigilOS_Cloud** (producción) | rafagye@gmail.com | `rbxfajwntdfluksybdhe` | Virginia (us-east-1) | Producción real — **no** se usa desde Cursor |

## Qué va en `.env` de VigilOS_Cursor

```env
DATABASE_URL=sqlite:///./vigilos_cursor.db
SUPABASE_DEV_PROJECT_REF=cbkdvwqoszqercmrjygh
REMOTE_DATABASE_URL=postgresql://postgres.cbkdvwqoszqercmrjygh:TU_CLAVE%40@aws-1-us-west-2.pooler.supabase.com:5432/postgres
VIGILOS_CLOUD_DB_HOST=db.rbxfajwntdfluksybdhe.supabase.co
```

- **SQLite** = copia local en `backend/vigilos_cursor.db`.
- **REMOTE** = réplica en Oregon (sync automático).
- **VIGILOS_CLOUD_DB_HOST** = el código **rechaza** si `REMOTE` o `DATABASE_URL` apuntan a Virginia por error.

### Pooler en Windows

La conexión directa `db.cbkd….supabase.co` suele fallar por DNS/IPv6. En el panel Supabase → **Connect** → **Session pooler**:

- Usuario: `postgres.cbkdvwqoszqercmrjygh`
- Host: suele ser **`aws-1-us-west-2.pooler.supabase.com`** (no `aws-0` en proyectos nuevos)
- Puerto: `5432` (session) o `6543` (transaction)

## Flujo local

1. Garita escribe en **SQLite**.
2. `db_sync` sube/baja cambios a **Oregon** cada ~60 s y tras cada visita.
3. BAND / Cloud Run leen la misma `REMOTE` si despliegas con la URL de Oregon.

## Probar conexión

```bat
backend\.venv\Scripts\python.exe scripts\probar_supabase.py
```

## No mezclar con VigilOS_Cloud

- No unificar URLs entre proyectos.
- Datos de prueba en Oregon **no** pisan Virginia.
- Si Oregon muestra 0 visitas, es normal al inicio; registra en garita y sincroniza.
