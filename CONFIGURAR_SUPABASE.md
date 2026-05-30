# Cómo configurar Supabase en el archivo `.env`

## ¿Qué es Supabase?

**Supabase** no es una línea mágica del `.env`. Es un **servicio en internet** (como Gmail, pero para bases de datos):

- Web: https://supabase.com  
- Cuenta: **`pcdoctorgye@gmail.com`** — proyecto **`cbkdvwqoszqercmrjygh`** (Oregon, us-west-2).  
- En Windows use el **Session pooler** (no solo la URL directa):

```env
REMOTE_DATABASE_URL=postgresql://postgres.cbkdvwqoszqercmrjygh:TU_CLAVE%40@aws-1-us-west-2.pooler.supabase.com:5432/postgres
```

- **Producción** (otra cuenta): `rafagye@gmail.com` → `rbxfajwntdfluksybdhe` (Virginia).  
  En VigilOS_Cursor solo va en `VIGILOS_CLOUD_DB_HOST` para **bloquear** conexiones accidentales.

Ver también: `docs/SUPABASE_VIGILOS_CURSOR.md`

Esa base en la nube guarda los mismos datos que tu archivo local `backend\vigilos_cursor.db`, y el sistema los **replica** entre los dos.

**Antigravity** = programa para programar. **No** es la base de datos.  
**Supabase** = la base de datos en internet.

---

## ¿Dónde se configura en tu PC?

En **un solo archivo**:

```
VigilOS_Cursor\.env
```

(ruta completa en tu PC: carpeta del proyecto, mismo nivel que `iniciar_vigilos_cursor.bat`)

---

## Las dos líneas de base de datos

| Variable en `.env` | Qué es |
|--------------------|--------|
| `DATABASE_URL` | Base **en tu PC** (archivo SQLite). Ya la tienes. |
| `REMOTE_DATABASE_URL` | Base **en Supabase** (PostgreSQL en la nube). **Esta faltaba**; ya está añadida con un marcador. |

No existe una variable llamada `SUPABASE=...`. El nombre correcto es **`REMOTE_DATABASE_URL`**.

---

## Qué debes editar tú (solo 1 cosa)

Abre `.env` y busca esta línea:

```env
REMOTE_DATABASE_URL=postgresql://postgres:TU_PASSWORD_SUPABASE@db.cbkdvwqoszqercmrjygh.supabase.co:5432/postgres
```

Cambia **`TU_PASSWORD_SUPABASE`** por la contraseña que elegiste al crear el proyecto en supabase.com.

**Si tu contraseña termina en `@`** (ej. `PCD0ct0r2026@`), en el `.env` escribe **dos** `@` seguidos antes de `db.`:

```env
REMOTE_DATABASE_URL=postgresql://postgres:PCD0ct0r2026@@db.cbkdvwqoszqercmrjygh.supabase.co:5432/postgres
```

El primero cierra la contraseña; el segundo separa el host. El backend convierte `@@db` en `%40@db` automáticamente.

Alternativa: codificar solo el `@` de la clave como `%40`:

```env
REMOTE_DATABASE_URL=postgresql://postgres:PCD0ct0r2026%40@db.cbkdvwqoszqercmrjygh.supabase.co:5432/postgres
```

Ejemplo (inventado):

```env
REMOTE_DATABASE_URL=postgresql://postgres:MiClaveSecreta123@db.cbkdvwqoszqercmrjygh.supabase.co:5432/postgres
```

Guarda el archivo y **reinicia** el backend (cierra la ventana negra del backend y vuelve a ejecutar `iniciar_vigilos_cursor.bat`).

---

## ¿Dónde saco la contraseña?

1. https://supabase.com → inicia sesión  
2. Abre el proyecto **vigilos-cursor** (o como lo hayas llamado)  
3. **Project Settings** (engranaje) → **Database**  
4. Ahí ves la **connection string** o puedes **reset database password** si no la recuerdas  

La URL que te dieron es exactamente esa, solo falta poner la contraseña en lugar de `[YOUR-PASSWORD]` o `TU_PASSWORD_SUPABASE`.

---

## ¿Funciona sin Supabase?

**Sí**, en modo local solo con:

```env
DATABASE_URL=sqlite:///./vigilos_cursor.db
```

Sin contraseña en `REMOTE_DATABASE_URL` (o dejando `TU_PASSWORD_SUPABASE` sin cambiar), el sistema **sigue en tu PC** pero:

- No replica a la nube  
- El botón **Sincronizar BD** dirá que falta configuración remota  

---

## Comprobar que quedó bien

1. Reinicia el backend  
2. Abre en el navegador: http://localhost:8001/health  
3. Busca algo como: `"remote_configured": true` dentro de `"sync"`  

Si dice `false`, la contraseña o la URL están mal.
