---
title: "Architecture as built"
area: architecture
tags: [architecture]
source: "archive, checked against the code on 2026-12-12"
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
| Indexing and reasoning | `backend/app/indexing`, `backend/app/reasoning` | summaries, embeddings, questions |
| Documentation and review | `backend/app/docgen`, `backend/app/reviews` | generated docs, pull request review |
| Guardrails | `backend/app/guardrails` | checks on generated output |
| Exports | `backend/app/exports` | CSV, SARIF, Markdown, software bill of materials |
| Core | `backend/app/core` | settings, ingestion, tasks, middleware, audit |
| Storage | `backend/app/storage` | one set of database models shared by everything |
| Frontend | `frontend/` | Next.js application; its own notes are in `frontend/docs/` |

## Known weaknesses

- `app.core` imports `app.api`, `app.auth`, `app.analysis` and `app.indexing`: the base layer depends on the top.
- `app.analysis` reads database models, so analysis cannot be tested or reused without storage.
- Routes hold queries and business rules; there is no application layer.
- One `models.py` holds every table.
- Background work shares the API process: a restart loses running ingestions.
- The Alembic migration does not run, and covers only part of the tables.
- The frontend has no tests although its `package.json` has test scripts, and no lock file.
