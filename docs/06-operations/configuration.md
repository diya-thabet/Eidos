---
title: "Configuration"
area: operations
tags: [operations]
source: "code as of 2026-12-12"
status: live
last_updated: 2026-12-12
---

# Configuration

Settings come from environment variables starting `EIDOS_`, or `backend/.env`. Every variable is listed in
`backend/.env.example`.

| Variable | Note |
|---|---|
| `EIDOS_AUTH_ENABLED` | off by default. Turn it on for anything others can reach |
| `EIDOS_SECRET_KEY` | required with sign-in on; startup refuses the default |
| `EIDOS_WEBHOOK_SECRET` | required for webhooks with sign-in on |
| `EIDOS_DATABASE_URL` | PostgreSQL by default |
| `EIDOS_IN_MEMORY_DB` | SQLite for local use and tests |

Stored Git tokens and LLM provider keys are encrypted with a key derived from `EIDOS_SECRET_KEY`. After changing
the key, re-enter them: the old ones can no longer be read.

The sample Kubernetes files in `k8s/` do not turn sign-in on: do not expose that deployment as it is.
Older run and deployment guides are in [the archive](../archive/QUICKSTART.md) and may be out of date.
