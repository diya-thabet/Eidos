---
title: "Architecture as built"
area: architecture
tags: [architecture]
source: "code as of 2026-12-12"
status: live
last_updated: 2026-12-12
---

# Architecture as built

## Parts

| Part | Folder | Role |
|---|---|---|
| API | `backend/app/api` | HTTP routes; many also query the database themselves |
| Sign-in and access | `backend/app/auth` | OAuth, passwords, tokens, API keys, repository access |
| Analysis | `backend/app/analysis` | parsers, symbol graph, health rules, metrics |
| Indexing and reasoning | `backend/app/indexing`, `backend/app/reasoning` | summaries, embeddings, questions and answers |
| Documentation and review | `backend/app/docgen`, `backend/app/reviews` | generated docs, pull request review |
| Guardrails | `backend/app/guardrails` | checks on model output |
| Storage | `backend/app/storage` | one set of database models shared by everything |
| Frontend | `frontend/` | Next.js application |

## A request

Every request passes the middleware, then the repository guard (`app/auth/access.py`), then the route's scope
check. Ingestion runs as a background task in the API process: clone, parse, build the graph, store.

## Known weaknesses

- `app.core` imports `app.api`, `app.auth`, `app.analysis` and `app.indexing`: the base layer depends on the top.
- `app.analysis` reads database models, so analysis cannot be tested or reused without storage.
- Routes hold queries and business rules; there is no application layer.
- One `models.py` holds every table.
- Background work shares the API process: a restart loses running ingestions.
- Redis and Qdrant are configured and started by Docker Compose, but indexing defaults to an in-memory store.
- `alembic/` has one migration; SQLite adds missing columns by hand in `app/main.py`.
- The frontend has no tests although its `package.json` has test scripts.
