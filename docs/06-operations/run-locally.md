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

## Database

Eidos runs on PostgreSQL only. Docker Compose starts one and creates the tables:

```bash
docker compose -f ../../deploy/docker-compose.yml up -d postgres
alembic upgrade head
```

The server does not create or change tables itself. On a database that is behind, it stops at startup and says so.
Run `alembic upgrade head` again after updating Eidos.

A database made by an earlier version has tables but no migration record. Compare it with
[the data model](../02-architecture/data-model.md), then run `alembic stamp head` once.

## Start

In `src/backend/.env`:

```env
EIDOS_AUTH_ENABLED=true
EIDOS_SECRET_KEY=<a long random value>
EIDOS_DATABASE_URL=postgresql+asyncpg://eidos:eidos@localhost:5432/eidos
EIDOS_CORS_ORIGINS=["http://localhost:3000"]
EIDOS_SUPERADMIN_EMAIL=<your address>
```

```bash
uvicorn eidos.main:app --port 8000
python -m eidos.worker        # in a second terminal: it runs the analyses
```

To try it without sign-in, on your own machine only, leave `EIDOS_AUTH_ENABLED` unset.

Create the superadmin account before the server is reachable by anyone else.

## Check

`/health`, then `/health/ready`, then the interactive API at `/docs`.

## Frontend

From `src/frontend/` (Node 24): `npm ci`, then `npm run dev` (http://localhost:3000). The API address is
`EIDOS_API_URL`, `http://localhost:8000` if unset; to change it, copy `.env.example` to `.env.local`.
