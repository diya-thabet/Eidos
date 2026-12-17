---
title: "Engineering rules: Eidos"
area: llm
tags: [llm]
source: "code as of 2026-12-12"
status: live
last_updated: 2026-12-12
---

# Engineering rules: Eidos

The general way of working is the `cranky-cto` skill. This file holds what is specific to Eidos.
When rules conflict: the owner's words, then security and legal duties, then this file, then ADRs, then plans.

## Product invariants (breaking one is severity 1)

Proposed from the code; the owner confirms or changes them.

| # | Invariant | How it is enforced |
|---|---|---|
| I-1 | Nobody reaches a repository they were not given access to | `eidos/auth/access.py`, `tests/test_access_control.py` |
| I-2 | Server settings and roles change only by someone allowed to | role and scope checks, same test file |
| I-3 | Git tokens and LLM keys are stored encrypted and never returned or logged | `eidos/auth/crypto.py` |
| I-4 | An answer about code cites real files and symbols | `eidos/guardrails/` |

A new route that reaches a repository names it `{repo_id}` in the path, so the guard covers it. A route that
takes repository ids any other way (request body, search results) filters them itself and gets its own test.

## Stack and module rules

Python 3.11 or newer, FastAPI, SQLAlchemy (async), PostgreSQL only, tree-sitter parsers. Frontend: Next.js
and TypeScript in `src/frontend/`. Module boundaries: [ADR 0001](../adr/0001-backend-feature-modules.md).

## Commands

Run from `src/backend/`:

```bash
pip install -e ".[dev]"
ruff check .
mypy eidos
pytest --cov=eidos
uvicorn eidos.main:app --reload
python -m eidos.worker        # second terminal; without it analyses stay pending
```

Run from `src/frontend/`:

```bash
npm ci
npm run lint && npm run typecheck && npm test
npm run build && npm run test:e2e
```

After an API change, write `app.openapi()` to `src/frontend/openapi.json`, then `npm run api:types`.

From the repository root:

```bash
python tools/docs/check_links.py
python -m pytest tools/ci/test_merge_guard.py
python tools/ci/merge_guard.py <pr-number>
```

## Code health

CodeScene project `Eidos` (id 88803). A change never lowers a file's health; new files score 10.
Targets and the current state: [code health](../05-quality/code-health.md).

## Definition of Done

- [ ] Behaviour has a test that was seen to fail; unhappy paths covered
- [ ] Ruff, mypy and pytest pass locally and in CI
- [ ] New routes are covered by the access-control test
- [ ] CodeScene safeguard passes
- [ ] Docs and hand-off updated; link check reports 0
