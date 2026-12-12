---
title: "Backlog"
area: management
tags: [management]
source: "code as of 2026-12-12"
status: live
last_updated: 2026-12-12
---

# Backlog

In order. One pull request each.

1. Formatting: apply `ruff format` to the whole backend, alone.
2. CI gates: format check, pinned tool versions and actions, secret and dependency scan, link check, merge guard
   tests, frontend lint and type check, coverage gate at 90 %.
3. Architecture test with today's violations listed; fix `app.core` importing upward.
4. Module moves ([ADR 0001](../adr/0001-backend-feature-modules.md)): identity, repositories, analysis, knowledge,
   documentation, review.
5. Remove `frontend-lite` after checking which screens exist only there; add frontend tests.
6. CodeScene pull request gate, then the remaining hotspots.

Security follow-ups:

- Turn sign-in on in the Kubernetes sample.
- Restrict which hosts the branch listing may contact.
- Require a verified e-mail before any account gets a privileged role.
- Replace `require_repo_access`, now unused by routes, with the functions in `app/auth/access.py`.
