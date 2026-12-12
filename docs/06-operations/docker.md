---
title: "Docker"
area: operations
tags: [operations]
source: "docs/archive/DOCKER_GUIDE.md, compared with deploy/ on 2026-12-12, not run"
status: live
last_updated: 2026-12-12
---

# Docker

`src/backend/Dockerfile` builds two images from the same code.

| Target | Sign-in | Extra |
|---|---|---|
| `client` | set by you (Compose turns it on) | two workers, health check |
| `internal` | off | tests, linters, reload, debugger port 5678 |

```bash
cd deploy
docker compose up -d --build                      # API with PostgreSQL, Redis, Qdrant
docker compose --profile internal up -d --build   # development API with reload
docker compose logs -f api
```

The API reads `src/backend/.env`, so set `EIDOS_SECRET_KEY` there first. Data lives in the `pgdata17`, `qdrant_data`
and `repos_data` volumes. The `migrate` service creates and updates the tables before the API starts.

Build an image alone:

```bash
cd src/backend
docker build --target client -t eidos:latest .
```

The sample Compose file uses the database password `eidos` and publishes PostgreSQL, Redis and Qdrant ports.
Change both before using it on a shared machine.
