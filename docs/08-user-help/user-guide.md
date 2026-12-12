---
title: "User guide"
area: help
tags: [help]
source: "archive, checked against the code on 2026-12-12"
status: live
last_updated: 2026-12-12
---

# User guide

In the paths below, `S` stands for `/repos/{repo_id}/snapshots/{snapshot_id}`. List endpoints are paged with
`limit` (1 to 1000, default 100) and `offset`.

## Explore the code

| To | Call |
|---|---|
| list symbols (`kind`, `file_path`) | `GET S/symbols` |
| list relationships (`edge_type`, `source`, `target`) | `GET S/edges` |
| see callers, callees and members | `GET S/graph/{name}` |
| see who calls a symbol | `GET S/symbols/{name}/callers` |
| add your own note | `PATCH S/symbols/{name}/notes` |
| get totals, entry points, hotspots | `GET S/overview` |
| draw a diagram | `GET S/diagram?diagram_type=class` or `module` |
| search | `GET S/search?q=...`, `GET S/fulltext?q=...` |
| compare two snapshots | `GET S/diff/{other_snapshot_id}` |

## Ask a question

`POST S/ask` with `{"question": "...", "target_symbol": "optional"}`. Check the evidence before relying on the
answer.

## Review a change

`POST S/review` with `{"diff": "<unified diff>"}` gives findings, affected callers and a risk score.
`GET S/reviews` lists earlier ones.

## Generate documentation

`POST S/docs` creates documents, `GET S/docs` lists them, `GET S/docs/export?format=html` exports them
(`markdown`, `html`, `docusaurus`, `confluence`, `github_wiki`).

## Check quality

| To | Call |
|---|---|
| run the health rules | `POST S/health` |
| get the graded score | `GET S/health-score`, over time `GET /repos/{repo_id}/health-history` |
| keep findings and see what changed | `POST S/health/findings`, `GET S/health/diff/{previous}` |
| complexity, clones, coupling, dead code, call cycles | `GET S/complexity`, `clones`, `coupling`, `dead-code`, `call-cycles` |
| dependencies, authors, hotspots | `GET S/dependencies`, `contributors`, `hotspots` |
| upload test coverage (coverage.py JSON) | `POST S/coverage` |
| define and run a gate | `POST /repos/{repo_id}/quality-gates`, `POST S/evaluate-gate/{gate_id}` |

## Take data out

`GET S/export` (JSON), `export/csv`, `export/sarif` (GitHub code scanning), `export/markdown`,
`export/sbom?format=cyclonedx|spdx`. `GET S/portable` downloads a `.eidos` file that
`POST /repos/{repo_id}/import` restores on another server.

## Automate

Point a Git host webhook at `/webhooks/github`, `/webhooks/gitlab` or `/webhooks/push`: a push to the default
branch is analysed. Secrets are described in [security](../02-architecture/security.md).

## Share and organise

Give people or teams access to a repository ([levels](../03-domain/catalogues/roles-and-permissions.md)), tag
snapshots, and delete old ones in bulk.
