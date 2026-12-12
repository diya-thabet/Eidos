---
title: "Backlog"
area: management
tags: [management]
source: "code as of 2026-12-12 and the archived plans"
status: live
last_updated: 2026-12-12
---

# Backlog

In order. One pull request each. The wider plan: [redesign plan](../04-phases/redesign-plan.md).

## Now

Phases are in the [redesign plan](../04-phases/redesign-plan.md). Next in line:

1. Record the API contract (OpenAPI snapshot) and check it in CI; set the coverage gate from CI's figure.
2. Move to `src/backend` and `src/frontend`; rename the package `app` to `eidos`.
3. PostgreSQL only, with a migration that runs: `alembic upgrade head` crashes today (a `ForeignKey` object is
   reused in `001_initial.py`) and covers only part of the tables, with columns missing.
4. Engine package and command line, with an import test guarding the boundary.
5. Speed on large repositories: health scoring and snapshot import.
6. CodeScene pull request gate, then the remaining hotspots.

## Security

- Review which roles may use the model endpoints.
- Strengthen account verification.
- Turn sign-in on in the Kubernetes sample.
- Restrict which hosts the branch listing may contact.
- Run the input sanitizer before questions and diffs reach a model.
- Record repository and settings changes in the audit log.
- Server-side logout.
- Replace `require_repo_access`, unused by routes, with the functions in `eidos/auth/access.py`.

## Built but not connected

The owner approved deleting these ([plan](../04-phases/redesign-plan.md), phase 4):

- Quotas, plans and usage metering (`require_quota` is on no route).
- Qdrant vector store, Redis, `EIDOS_OPENAI_API_KEY`.

To be replaced: placeholder summaries and hash embeddings.

## Ideas from the old plans, not started

Job queue for ingestion; billing; organisations with SSO; CI step that comments on pull requests; editor
extensions; scheduled analysis; outgoing notifications.
