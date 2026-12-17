---
title: "Troubleshooting"
area: operations
tags: [operations]
source: "archive, checked against the code on 2026-12-12"
status: live
last_updated: 2026-12-12
---

# Troubleshooting

| Problem | Cause and fix |
|---|---|
| Server stops at start with "Set EIDOS_SECRET_KEY" | sign-in is on with the public default key: set your own |
| Database connection fails | PostgreSQL not running, or the URL does not start `postgresql+asyncpg://` |
| "Could not run migrations on startup" | known: the migration fails and tables are created from the models |
| Server stops with "the database is at ..." | run `alembic upgrade head` in `src/backend/` |
| Server stops with "cannot reach the database" | start PostgreSQL, or fix `EIDOS_DATABASE_URL` |
| Snapshot stays `pending` | no worker is running: start `python -m eidos.worker` |
| Snapshot stays `running` | its worker is busy, or died and none is running to take over |
| Answers are plain lists | no model configured, which is expected |
| Search by meaning is poor | hash embeddings, not semantic ones |
| Vector search empty after restart | vectors are held in memory: index again |
| Stored tokens or provider keys no longer work | `EIDOS_SECRET_KEY` changed: enter them again |
| 401 on every request | send `Authorization: Bearer` or `X-API-Key`, or turn sign-in off locally |
| 429 | rate limit |
| Port in use | `uvicorn eidos.main:app --port 8001` |
