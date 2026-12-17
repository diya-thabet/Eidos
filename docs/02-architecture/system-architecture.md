---
title: "System architecture"
area: architecture
tags: [architecture]
source: "archive, checked against the code on 2026-12-12"
status: live
last_updated: 2026-12-12
---

# System architecture

## Context

```mermaid
flowchart LR
    DEV[Developer or reviewer] --> WEB[Next.js frontend]
    CI[CI pipeline] -->|API key| API
    WEB --> API[Eidos API]
    GIT[Git host] -->|webhook| API
    API -->|clone| GIT
    API --> DB[(PostgreSQL)]
    API -.optional.-> LLM[OpenAI compatible model]
    API --> OAUTH[GitHub and Google sign-in]
```

## Containers

`deploy/docker-compose.yml` starts PostgreSQL 17 with pgvector, the API and the web app. A `migrate` service
creates and updates the tables first. A second compose profile runs the `internal` image with reload. The API answers
requests and only queues analyses; a `worker` (`python -m eidos.worker`) runs them.

## Jobs

A snapshot that is `pending` or `running` is a job. A worker takes the oldest one nobody holds and keeps a
PostgreSQL advisory lock on it while it works. A dead worker's lock is dropped by the database, so the next worker
does that analysis again from the start. After three attempts that never finished, it is marked `failed`.

## Startup

1. Refuse to start if sign-in is on with the default secret key.
2. Refuse to start if the database cannot be reached or is not at the newest migration.

Migrations run as their own step (`alembic upgrade head`), never inside the server.

## A request

1. Middleware: cross-origin rules, rate limit, access log, request id, error handler, metrics.
2. Repository guard, for any path with `{repo_id}`.
3. The route's role or scope check.
4. The handler; most query the database directly.

Errors never return a stack trace; the log carries it with the request id.

## Background work

| Trigger | How it runs | Retry |
|---|---|---|
| `POST /repos/{repo_id}/ingest` | FastAPI background task | none |
| webhook push | asyncio task | 3 attempts, growing delay |

A restart loses runs in progress; their snapshot stays `running`.

## Why one application

The old plans chose one deployable application over services: one team, simple operation. If load demands it,
ingestion workers and the model-facing parts are the first candidates to separate.
