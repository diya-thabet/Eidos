---
title: "Configuration"
area: operations
tags: [operations]
source: "archive, checked against the code on 2026-12-12"
status: live
last_updated: 2026-12-12
---

# Configuration

Settings come from environment variables starting `EIDOS_`, or `src/backend/.env`. All of them, with defaults:
[settings reference](settings-reference.md).

| Variable | Note |
|---|---|
| `EIDOS_AUTH_ENABLED` | off by default. Turn it on for anything others can reach |
| `EIDOS_SECRET_KEY` | required with sign-in on; startup refuses the default |
| `EIDOS_WEBHOOK_SECRET` | required for webhooks with sign-in on |
| `EIDOS_SUPERADMIN_EMAIL` | the account with this address becomes superadmin |
| `EIDOS_DATABASE_URL` | PostgreSQL by default; `sqlite+aiosqlite:///./eidos.db` for local use |
| `EIDOS_CORS_ORIGINS` | `["*"]` by default: restrict in production |
| `EIDOS_DELETE_CLONES_AFTER_INDEXING` | keep true unless you need the clones |
| `EIDOS_LLM_*` | see [language model providers](../02-architecture/llm-providers.md) |

Stored Git tokens and provider keys are encrypted with a key derived from `EIDOS_SECRET_KEY`. After changing it,
enter them again.

A superadmin can change some settings while the server runs (`PATCH /settings`); the change is lost on restart.
