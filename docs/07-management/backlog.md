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

- **Wrong call target.** A plain call such as `escape(s)` is attributed to a method with the same name
  (`Markup.escape` in markupsafe), so the module function shows no callers. Seen on 2026-12-13.
- **Weak answers.** "Who calls escape?" is classified as a general question and answered with a generic summary.

1. Engine package and command line, with an import test guarding the boundary.
2. Speed on large repositories: health scoring and snapshot import.
3. CodeScene pull request gate, then the remaining hotspots.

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
