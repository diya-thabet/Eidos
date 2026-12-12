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
    API --> DB[(PostgreSQL or SQLite)]
    API -.optional.-> LLM[OpenAI compatible model]
    API --> OAUTH[GitHub and Google sign-in]
```

## Containers

`deploy/docker-compose.yml` starts PostgreSQL 16, Redis 7, Qdrant 1.9.7 and the API. A second compose profile
runs the `internal` image with reload. One API process does everything: requests and ingestion.

## Startup

1. Refuse to start if sign-in is on with the default secret key.
2. SQLite: create tables, then add the columns `create_all` cannot.
3. Other databases: run Alembic; if that fails, create the tables from the models and log a warning.

The Alembic migration does not currently run (see the [backlog](../07-management/backlog.md)), so step 3 takes
the fallback.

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
