# 0001: Backend feature modules with enforced layers

- Status: Accepted
- Date: 2026-12-12

## Context

Packages are split by technical kind. The base package imports the API, routes query the database, and every
feature shares one models file, so a change in one feature spreads and nothing stops new shortcuts.

## Options considered

1. Keep the folders, fix the wrong-way imports, add a test. Little churn; features stay tangled.
2. Feature modules with layers. More moves; boundaries become visible and testable.
3. Separate services. No need: one team, one deployment.

## Decision

Option 2, chosen by the owner. A modular monolith:

```
app/shared/                     ids, errors, clock, settings
app/modules/<name>/domain/          rules and types; no framework, no database
app/modules/<name>/application/     use cases; talks to storage through interfaces
app/modules/<name>/infrastructure/  database, git, LLM adapters
app/modules/<name>/api/             routes and request shapes
app/modules/<name>/contracts.py     the only thing other modules may import
```

Planned modules: identity, repositories, analysis, knowledge (indexing and reasoning), documentation, review.

Rules, enforced by an architecture test: `domain` imports only `domain` and `shared`; `application` never imports
`api` or `infrastructure`; a module imports another only through `contracts`.

## Consequences

- One pull request per module, with no behaviour change, after CI has its gates.
- Moved code must reach CodeScene's standard for new code, so each move includes cleanup.
- Until a module moves, the test lists its known violations, and that list may only shrink.
