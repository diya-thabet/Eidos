---
title: "Docker"
area: operations
tags: [operations]
source: "deploy/, started and checked by CI"
status: live
last_updated: 2026-12-17
---

# Docker

`src/backend/Dockerfile` builds two images from the same code.

| Target | Sign-in | Extra |
|---|---|---|
| `client` | set by you (Compose turns it on) | two workers, health check |
| `internal` | off | tests, linters, reload, debugger port 5678 |

```bash
cd deploy
docker compose --profile client up -d --build     # web interface on :3000, API on :8000
docker compose --profile internal up -d --build   # the same with a development API that reloads
docker compose --profile client logs -f api web
```

The `worker` service runs the analyses; without it they stay `pending`. `docker compose --profile client up -d
--scale worker=3` runs three at once.

Name a profile: without one, only PostgreSQL starts. `tools/ci/stack_smoke.py` checks a started
stack from the outside; CI runs it when anything deployed changes.

The API reads `src/backend/.env`, so set `EIDOS_SECRET_KEY` there first. Data lives in the `pgdata17` and `repos_data` volumes. The `migrate` service creates and updates the tables before the API starts.

Build an image alone:

```bash
cd src/backend
docker build --target client -t eidos:latest .
```

The sample Compose file uses the database password `eidos` and publishes the PostgreSQL port.
Change both before using it on a shared machine.
