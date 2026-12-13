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
| API | `src/backend/eidos/api` | HTTP routes; many also query the database themselves |
| Sign-in and access | `src/backend/eidos/auth` | OAuth, passwords, tokens, API keys, repository access |
| Engine | `src/backend/eidos/engine` | parsers, symbol graph, health rules, metrics; no database or web imports |
| Command line | `src/backend/eidos/cli` | `eidos analyze <folder>` |
| Analysis | `src/backend/eidos/analysis` | storing results, following findings between snapshots |
| Indexing and reasoning | `src/backend/eidos/indexing`, `src/backend/eidos/reasoning` | summaries, embeddings, questions |
| Documentation and review | `src/backend/eidos/docgen`, `src/backend/eidos/reviews` | generated docs, pull request review |
| Guardrails | `src/backend/eidos/guardrails` | checks on generated output |
| Exports | `src/backend/eidos/exports` | CSV, SARIF, Markdown, software bill of materials |
| Core | `src/backend/eidos/core` | settings, ingestion, tasks, middleware, audit |
| Storage | `src/backend/eidos/storage` | one set of database models shared by everything |
| Frontend | `src/frontend/` | Next.js application; its own notes are in `src/frontend/docs/` |

## Known weaknesses

- `eidos.core` imports `eidos.api`, `eidos.auth`, `eidos.engine` and `eidos.indexing`: the base layer depends on the top.
- Documentation and review still read database models, so only analysis runs without a server.
- Routes hold queries and business rules; there is no application layer.
- One `models.py` holds every table.
- Background work shares the API process: a restart loses running ingestions.
- The frontend has no tests although its `package.json` has test scripts, and no lock file.
