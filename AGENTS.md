# AGENTS.md

## Cursor Cloud specific instructions

VigilOS_Cursor is a FastAPI + React/Vite security checkpoint app. Use the **Cursor line ports** (not Antigravity/Cloud: 8000/5173/8080).

### Services (minimum local dev)

| Service | Port | Start command |
|---------|------|---------------|
| Backend API | 8001 | `cd backend && source .venv/bin/activate && PYTHONPATH=src uvicorn main:app --host 0.0.0.0 --port 8001` |
| Frontend | 5175 | `cd frontend && npm run dev -- --port 5175 --strictPort --host` |
| Bridge (optional) | 8081 | `cd bridge && pip install -r requirements.txt && uvicorn main:app --host 127.0.0.1 --port 8081` |

First-time Linux setup (equivalent to `scripts/preparar_entorno_cursor.bat` on Windows):

```bash
test -f .env || cp .env.cursor.example .env
python3 scripts/completar_env.py
python3 -m venv backend/.venv   # requires python3.12-venv if ensurepip missing
backend/.venv/bin/pip install -r backend/requirements.txt
npm --prefix frontend install
```

If `python3 -m venv` fails with "ensurepip is not available", install once: `sudo apt-get install -y python3.12-venv`.

### Config

- Root `.env` from `.env.cursor.example` (gitignored). Local DB: `DATABASE_URL=sqlite:///./vigilos_cursor.db` → `backend/vigilos_cursor.db`.
- Frontend dev API URLs: `frontend/.env.development` (`VITE_API_BASE_URL=http://localhost:8001`).
- Backend loads root `.env` via `backend/src/bootstrap_env.py`.

### Lint / test / build

- **Lint:** No ESLint/Ruff scripts in repo.
- **Tests:** `cd backend && .venv/bin/pip install pytest && .venv/bin/python -m pytest tests/ -q`
- **Build:** `cd frontend && npm run build`

### Gotchas

- First registered user becomes `admin` with `aprobado=true`; later users need admin approval.
- On the login UI, choose **Modo local** (API 8001), not cloud.
- `REMOTE_DATABASE_URL` / Supabase sync is optional for local CRUD; sync errors in `/health` do not block core flows.
- Windows `.bat` launchers in `scripts/` are the primary documented path; Linux agents use the shell commands above.
