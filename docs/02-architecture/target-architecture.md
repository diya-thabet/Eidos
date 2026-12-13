---
title: "Target architecture"
area: architecture
tags: [architecture]
source: "code review of 2026-12-12"
status: accepted
last_updated: 2026-12-12
---

# Target architecture

One engine, several doors. Decision: [ADR 0002](../adr/0002-engine-separate-from-server.md).

```mermaid
flowchart TB
    CLI[eidos command line] --> ENG
    ACT[CI action] --> CLI
    MCP[Assistant server, MCP] --> APP
    IDE[VS Code extension] --> CLI
    WEB[Next.js web] -->|/api/v1| API[HTTP API]
    API --> APP[Server modules]
    WRK[Worker] --> APP
    MCP --> ENG
    APP --> ENG[Engine: parse, graph, rules, docs, review]
    APP --> PG[(PostgreSQL: data, search, vectors, jobs)]
    APP -.optional.-> LLM[Model provider]
```

## Layout

```text
src/
  backend/
    pyproject.toml          one locked set of dependencies
    eidos/
      engine/               pure library: no database, no web framework
        languages/          one folder per language, on a shared base
        graph/  rules/  docs/  review/  answers/
      server/
        shared/             settings, database, security, errors, logging
        modules/<name>/     api/  application/  domain/  infrastructure/
        worker/
      cli/
      mcp/
    migrations/
    tests/                  engine/  modules/  contract/  end_to_end/
  frontend/                 Next.js application
deploy/                     container, compose, kubernetes
action/                     CI action
extensions/vscode/          editor extension
docs/   tools/
```

Server modules: identity, repositories, analysis, knowledge, documentation, review.

## Dependency rules, enforced by tests

1. `engine` imports nothing from `server`, `cli` or `mcp`, and no database or web library.
2. Inside a module, `domain` imports nothing outward; `api` calls `application`, never the database.
3. A module reaches another only through its `contracts.py`. <!-- eidos: ignore -->

## Choices

| Concern | Now | Target | Why |
|---|---|---|---|
| Database | PostgreSQL or SQLite or in memory | PostgreSQL only | test what runs |
| Vectors | in memory; Qdrant unused | pgvector | one thing to run and back up |
| Text search | `ILIKE` fallback | PostgreSQL full-text | same |
| Jobs | inside the web process | queue in PostgreSQL and a worker | survives restarts, scales out |
| Redis | started, unused | removed | nothing needs it |
| Embeddings | hashes | a local model by default, providers optional | search that works without a paid service |
| API | unversioned | `/api/v1`, OpenAPI as the contract | others can build on it |
| Web client | hand-written types | generated from OpenAPI, checked in CI | cannot drift |
| Sign-in | two half-built systems | the server issues sessions in secure cookies; OpenID later | one authority |
| Limits and counters | per process | shared, or at the proxy | correct with several instances |
| Logs and metrics | hand-made counters | structured logs, OpenTelemetry, Prometheus client | standard tools work |
| Dependencies | unpinned | lock file, updated by a bot | repeatable builds |
| Containers | run as root | non-root, minimal, signed, with a component list | basic production hygiene |
| Code structure analysis | names | keep tree-sitter; add precise indexes (SCIP or language servers) for the main languages later | fewer wrong edges |
| Health rules | 66, some judged by name | each rule measured on real repositories; keep, fix or delete | trust |

## Delete

`frontend-lite` (after the new web reaches parity), Redis, Qdrant, SQLite and demo modes, `create_all` at
startup, the placeholder summariser, hash embeddings, unused settings, quotas, plans and usage metering, archived documents once nobody opens them.

## Scaling

Stateless API instances behind a proxy; any number of workers taking jobs from the queue; one PostgreSQL with
read replicas when needed. No microservices: split the workers first, and only when measurements say so.

## Security

Sign-in on by default; verified accounts; hardened repository fetching (limits on size, time and destinations);
repository code is never executed; encrypted secrets with key rotation; audit of every change; scanned
dependencies and secrets; least-privilege pipeline and database accounts.
