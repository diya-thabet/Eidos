---
title: "Security"
area: architecture
tags: [architecture]
source: "archive, checked against the code on 2026-12-12"
status: live
last_updated: 2026-12-12
---

# Security

Authorisation is described in [roles and permissions](../03-domain/catalogues/roles-and-permissions.md).

## Signing in

| Method | How |
|---|---|
| GitHub | `GET /auth/login`, then `/auth/callback` |
| Google | `GET /auth/google/login`, then the callback; unverified addresses are rejected |
| E-mail and password | `POST /auth/signup` and `/auth/login`; minimum 6 characters |
| API key | header `X-API-Key: eidos_...`, optional scopes and expiry of 1 to 365 days |

A GitHub or Google sign-in is tied to the browser that started it: the login address stores a `state` in an
`HttpOnly`, `SameSite=Lax` cookie for ten minutes, and the callback refuses an answer that does not match it.
Open the login address on the same host name as the configured redirect URI (`localhost` and `127.0.0.1` count
as different hosts), or the cookie does not come back.

Sessions are HS256 tokens (24 hours, `Authorization: Bearer`). Logout is client side: a token stays valid until
it expires. API keys are stored as SHA-256 hashes and shown once.

With `EIDOS_AUTH_ENABLED=false` every request is an anonymous superadmin.

## Secrets

Git tokens and provider keys are encrypted with a key derived from `EIDOS_SECRET_KEY`; passwords are hashed
with bcrypt when installed, otherwise PBKDF2-SHA256.

## Input limits

Repository URLs must be http or https and may not name the local machine or the cloud metadata host; branch
names may not contain `..` or start with `/`; files over 1 MB are not read.

## Rate limit

Per client address, in memory: by default 10 requests a second with bursts of 500. Health, version and API
documentation paths are exempt. Cross-origin is `*` by default: set `EIDOS_CORS_ORIGINS` in production.

## Webhooks

| Endpoint | Check |
|---|---|
| `/webhooks/github` | `X-Hub-Signature-256` HMAC |
| `/webhooks/gitlab` | `X-Gitlab-Token` |
| `/webhooks/push` | `X-Webhook-Token` |

All use `EIDOS_WEBHOOK_SECRET`, required when sign-in is on.

## Audit

Permission refusals and permission changes are recorded, and admins can query, export and purge the log. Other
changes (creating or deleting a repository, changing settings) are **not** recorded.
