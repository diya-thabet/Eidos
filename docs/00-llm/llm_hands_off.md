---
title: "Hand-off: Eidos"
area: llm
tags: [llm]
source: "code as of 2026-12-12"
status: live
last_updated: 2026-12-12
---

# Hand-off: Eidos

The memory between sessions. Read it first; update it last.

## 1. Snapshot

Eidos analyses source code (eight languages): symbol graph, code health rules, documentation, pull request review
and questions about the code. FastAPI backend, Next.js frontend. Being brought up to the owner's standard.

## 2. Settled decisions

| ID | Date | Decision | Why |
|---|---|---|---|
| D1 | 2026-12-12 | `frontend/` (Next.js) is the product; `frontend-lite/` will be removed | typed, testable; it holds the worst files |
| D2 | 2026-12-12 | Old flat docs are archived in `docs/archive/`, not rewritten | owner's choice |
| D3 | 2026-12-12 | The backend moves to feature modules, one per pull request | [ADR 0001](../adr/0001-backend-feature-modules.md) |
| D4 | 2026-12-12 | The agent merges when CI is green; sensitive paths need the owner's yes | owner's choice |

## 3. Mistakes (do not repeat)

| Date | Mistake | Rule from now on |
|---|---|---|
| 2026-12-12 | Untracking files with `git rm --cached` deleted the local copies on the next branch update | copy local data aside before merging such a change |
| 2026-12-12 | A guard broke the intended read-only support role; only the full suite showed it | run the whole suite before opening a security pull request |

## 4. Traps and environment notes

- `pip list` on the owner's machine shows `eidos` installed from an old copy under OneDrive. Run tests from
  `backend/` here, or reinstall with `pip install -e ".[dev]"` from this folder.
- CI installs the newest tool versions (nothing is pinned), so CI can fail where the local run passes.
- Some files are not UTF-8 (`backend/.env.example`, archived docs). Edit them byte-safely.
- Embeddings use an in-memory store by default, so they are lost on restart.
- Changing `EIDOS_SECRET_KEY` makes stored tokens and LLM keys unreadable.
- Declare fixed paths (`/llm-providers/status`) before `/{provider_id}` ones.
- Routes declared as `@router.post("")` redirect a trailing slash: call `/repos`, not `/repos/`.
- On Windows, new Python files must be UTF-8 (a cp1252 dash breaks ruff). Delete temporary scripts.
- Upload endpoints need `python-multipart`.
- After changing routes, models, health rules or settings, run `python tools/docs/gen_reference.py`.
- CodeScene has no pull request gate yet; run its safeguard by hand before committing.

## 5. Current state

See [the backlog](../07-management/backlog.md).

## 6. Waiting on the owner

See [still wanted](../07-management/still_wanted_from_team.md).

## 7. Next steps (in order)

The order is in [the backlog](../07-management/backlog.md).

## 8. Session log (newest first)

### 2026-12-12: hygiene, access control, docs

- Done: red `main` fixed, build output untracked and merge guard added (PR 2); authorisation holes closed (PR 3);
  docs tree.
- Verified: backend tests, ruff and mypy in CI; CodeScene safeguard passed on the access-control change.
- Not done: formatting, CI gates, module moves, `frontend-lite` removal, hotspot refactoring.
