---
title: "Run locally"
area: operations
tags: [operations]
source: "archive, checked against the code on 2026-12-12"
status: live
last_updated: 2026-12-12
---

# Run locally

Needs Python 3.11 or newer and Git. From `src/backend/`:

```bash
python -m venv .venv
.venv\Scripts\activate        # Linux and macOS: source .venv/bin/activate
pip install -e ".[dev]"
```

## Demo mode: no database, no sign-in

```powershell
$env:EIDOS_DEMO_MODE = "true"
uvicorn eidos.main:app --reload --host 127.0.0.1 --port 8000
```

`EIDOS_DEMO_MODE` turns on SQLite and turns off sign-in and the rate limit. Keep it on your own machine.

## Real mode

In `src/backend/.env`:

```env
EIDOS_AUTH_ENABLED=true
EIDOS_SECRET_KEY=<a long random value>
EIDOS_DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/eidos
EIDOS_CORS_ORIGINS=["http://localhost:3000"]
EIDOS_SUPERADMIN_EMAIL=<your address>
```

```bash
docker compose -f ../../deploy/docker-compose.yml up -d postgres
uvicorn eidos.main:app --port 8000
```

Create the superadmin account before the server is reachable by anyone else.

## Check

`/health`, then `/health/ready`, then the interactive API at `/docs`.

## Frontend

From `src/frontend/`, copy `.env.example` to `.env.local`, then `npm install` and `npm run dev`
(http://localhost:3000).
