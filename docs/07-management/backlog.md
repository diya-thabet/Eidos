---
title: "Backlog"
area: management
tags: [management]
source: "code as of 2026-12-12 and the archived plans"
status: live
last_updated: 2026-12-12
---

# Backlog

In order. One pull request each. The wider plan, **proposed**: [redesign plan](../04-phases/redesign-plan.md).

## Now

1. Formatting: apply `ruff format` to the whole backend, alone.
2. CI gates: format check, pinned tool versions and actions, secret and dependency scan, link check, merge guard
   tests, coverage gate at 90 %.
3. Fix the database migration: `alembic upgrade head` crashes (a `ForeignKey` object is reused in
   `001_initial.py`) and covers only part of the tables, with columns missing. Test it against the models in CI.
4. Architecture test with today's violations listed; fix `app.core` importing upward.
5. Module moves ([ADR 0001](../adr/0001-backend-feature-modules.md)): identity, repositories, analysis,
   knowledge, documentation, review.
6. Remove `frontend-lite` after checking which screens exist only there; add a lock file, lint, type check and
   tests for `frontend/`.
7. CodeScene pull request gate, then the remaining hotspots.

## Security

- Review which roles may use the model endpoints.
- Strengthen account verification.
- Turn sign-in on in the Kubernetes sample.
- Restrict which hosts the branch listing may contact.
- Run the input sanitizer before questions and diffs reach a model.
- Record repository and settings changes in the audit log.
- Server-side logout.
- Replace `require_repo_access`, unused by routes, with the functions in `app/auth/access.py`.

## Built but not connected

Decide for each: connect it or remove it.

- Quotas: `require_quota` is on no route and usage is never recorded.
- Qdrant vector store, Redis, `EIDOS_OPENAI_API_KEY`.
- Model-written summaries and semantic embeddings.

## Ideas from the old plans, not started

Job queue for ingestion; billing; organisations with SSO; CI step that comments on pull requests; editor
extensions; scheduled analysis; outgoing notifications.
