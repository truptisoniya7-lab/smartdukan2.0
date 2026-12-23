# Smart Dukan 2.0 — Python Backend (FastAPI)

Async FastAPI backend replacing the original Node.js/Express service with full API, cookie, JWT (`RS256`), password-hash (`Argon2id` / `bcrypt`), and PostgreSQL schema parity.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run Dev Server

Runs on port `4000` (matches `frontend/vite.config.ts` proxy):

```powershell
uvicorn app.main:app --reload --port 4000
```

- Health check: `http://localhost:4000/healthz`
- Readiness check (DB + Redis): `http://localhost:4000/readyz`
- OpenAPI docs: `http://localhost:4000/docs`

## Seed Database

```powershell
python scripts/seed.py
```

## Migrations (Alembic)

```powershell
alembic revision --autogenerate -m "description"
alembic upgrade head
```

## Tests

```powershell
pytest -v
```
