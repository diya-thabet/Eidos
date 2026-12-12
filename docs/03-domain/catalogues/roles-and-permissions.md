---
title: "Roles and permissions"
area: domain
tags: [domain]
source: "archive, checked against the code on 2026-12-12"
status: live
last_updated: 2026-12-12
---

# Roles and permissions

Three checks apply to a request: the account's role, the scope, and the level on the repository. The exact
answer for each route is in the [API reference](../../02-architecture/api-reference.md).

## Account roles

| Role | Scopes | Repositories |
|---|---|---|
| `superadmin` | everything, including server settings | all |
| `admin` | all 16 scopes | all |
| `employee` | all except `admin:*` | those shared with them |
| `user` (default) | all except `admin:*` | those shared with them |
| `support` | read scopes and `admin:audit` | reads all, changes none |

## Scopes

`read:repos`, `write:repos`, `read:snapshots`, `write:snapshots`, `delete:snapshots`, `read:analysis`,
`read:coverage`, `write:coverage`, `read:gates`, `write:gates`, `write:reviews`, `write:docs`, `read:export`,
`admin:users`, `admin:plans`, `admin:audit`, and `*`.

An API key may do only what **both** its scopes and its owner's role allow.

## Repository levels

| Level | Can |
|---|---|
| `viewer` | read everything, ask and classify questions |
| `editor` | also ingest, review, generate docs, run health analysis and evaluations, tag, delete snapshots |
| `owner` | also rename or delete the repository |

The creator is the owner. No access answers 404, too little answers 403. A snapshot in the path must belong to
the repository in the path.

Granting and revoking access (`/repos/{repo_id}/permissions`) is stricter: only the creator of the repository
or an admin.

## Teams

Any user may create a team and becomes its admin. Team admins add members and can give the team access to a
repository they own; members then have that level.

## API keys

```bash
curl -X POST "http://localhost:8000/auth/api-keys?name=ci&scopes=read:repos,write:snapshots&expires_in_days=90" \
  -H "Authorization: Bearer <token>"
```
