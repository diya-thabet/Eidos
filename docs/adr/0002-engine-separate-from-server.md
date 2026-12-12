---
title: "ADR 0002: the engine is separate from the server"
area: adr
tags: [adr, architecture]
status: accepted
date: 2026-12-12
---

# ADR 0002: the engine is separate from the server

## Context

Eidos has to run in a terminal, a pipeline, an AI assistant and a web app. Today parsing and rules read database
models, and the behaviour lives in HTTP routes, so only the web server can use it.
[ADR 0001](0001-backend-feature-modules.md) splits the backend by feature but keeps everything inside one server.

## Decision

- `eidos.engine` is a library with no database and no web framework: source in, facts, findings and documents out.
- The server, the command line and the assistant server are adapters around it.
- ADR 0001 stays for the server: feature modules with `domain`, `application`, `infrastructure` and `api`. Its
  `analysis`, `documentation` and `review` modules keep storage and routes; their logic moves to the engine.
- Code lives in `src/backend` and `src/frontend`; the package is renamed from `app` to `eidos`.

## Consequences

Good: a pipeline needs no server or database; rules are tested without either; others can embed the engine.
Bad: a large move, and engine results need mapping to stored records.

## Rejected

Feature modules alone (the engine stays trapped in the server). Microservices (cost without a measured need). A
rewrite in another language (loses tested behaviour; speed can be addressed where measurements show a need).
