---
title: "Hand-off: Eidos"
area: llm
tags: [llm]
source: "code as of 2026-12-12"
status: live
last_updated: 2026-12-24
---

# Hand-off: Eidos

The memory between sessions. Read it first; update it last.

## 1. Snapshot

Eidos analyses source code (eight languages): symbol graph, code health rules, documentation, pull request review
and questions about the code. FastAPI backend, Next.js frontend. Being brought up to the owner's standard.

## 2. Settled decisions

| ID | Date | Decision | Why |
|---|---|---|---|
| D1 | 2026-12-12 | `src/frontend/` (Next.js) is the product; `frontend-lite/` will be removed | typed, testable; it holds the worst files. Done on 2026-12-17. Note: today it is a mock-up and `frontend-lite/` is the working one |
| D2 | 2026-12-12 | Old flat docs are archived in `docs/archive/`, not rewritten | owner's choice |
| D3 | 2026-12-12 | The backend moves to feature modules, one per pull request | [ADR 0001](../adr/0001-backend-feature-modules.md) |
| D4 | 2026-12-12 | The agent merges when CI is green; sensitive paths need the owner's yes | owner's choice |
| D5 | 2026-12-12 | Rebuild step by step into an engine plus adapters under `src/` | [ADR 0002](../adr/0002-engine-separate-from-server.md), [plan](../04-phases/redesign-plan.md) |
| D6 | 2026-12-12 | Delete quotas, plans, metering, Redis, Qdrant; PostgreSQL only | owner's choice; nothing uses them |
| D7 | 2026-12-12 | Known first for trusted documentation; product ideas approved | [positioning](../01-product/positioning.md) |
| D8 | 2026-12-12 | Repository and plan stay public | owner's choice |
| D9 | 2026-12-17 | The agent merges green pull requests, sensitive paths included, and continues without asking; it still asks before deleting data, spending money or downloading software | owner: "i give u all permissions" |

## 3. Mistakes (do not repeat)

| Date | Mistake | Rule from now on |
|---|---|---|
| 2026-12-12 | Untracking files with `git rm --cached` deleted the local copies on the next branch update | copy local data aside before merging such a change |
| 2026-12-12 | A new test passed here and failed twice in CI, which installed newer libraries | run new tests with CI's pinned versions before pushing |
| 2026-12-13 | Linted `tools/` from the repository root and reported CI's lint clean; CI runs it from `src/backend` and failed | run CI's commands from the same directory CI uses |
| 2026-12-13 | A call-resolution rule was proven on Python only and was wrong in five other languages | a change to the graph gets a test per language it touches |
| 2026-12-13 | Called a checker's result good after measuring it only on the repository it was tuned on; on others 27 of 28 "false" reports were wrong | measure on data not used for tuning before claiming accuracy |
| 2026-12-13 | The server rebuilt the graph from the database in several places, each dropping fields; tests passed for months while it reported 0 errors | one loader (`eidos/analysis/loading.py`), with a test that the server finds what the command line finds |
| 2026-12-13 | Scores and gates filled unmeasured values with 0, so a limit on errors could never fail | never default a measurement; count it or leave it out and say so |
| 2026-12-12 | A guard broke the intended read-only support role; only the full suite showed it | run the whole suite before opening a security pull request |
| 2026-12-17 | Compose was documented and never run: its `migrate` service could not import the application, so the API never started | what is deployed is started in CI; "not run" in a document is a fault to fix |
| 2026-12-17 | Tests ran `python -m alembic`, which finds the code in the current folder; the image runs `alembic`, which does not | test the command a deployment runs, where it runs it |
| 2026-12-17 | A graph test gave a class a heat figure the server never produces; the colouring was grey for real data | check invented test data against the query that makes the real data |

## 4. Traps and environment notes

- Tests need PostgreSQL: `docker compose -f deploy/docker-compose.test.yml up -d`. On 2026-12-13 the agent used the
  owner's existing TimescaleDB image instead (container `eidos-test-pg`, now on port 55100 because Windows reserves 55432: set `EIDOS_TEST_DATABASE_URL`).
- If the tests hang before the first one, look at `pg_stat_activity` for queued `DROP DATABASE`: on 2026-12-16 a
  checkpoint in `eidos-test-pg` took 23 minutes (269,000 files). A fresh container of the same image with
  `-c fsync=off` ran the suite in 12 minutes. Test data only: never do this to a database that matters.
- A test that leaks a database session would block the next table clearing: the test engine has a lock timeout.
- The Python package is `eidos` (renamed from `app` on 2026-12-12). `app` now only means the FastAPI object in
  `eidos.main`. Test data still contains made-up `app.*` names: leave them.
- Layout since 2026-12-12: code in `src/backend` and `src/frontend`, containers in `deploy/`. An editable install made
  before that points at the old folder: reinstall with `pip install -e ".[dev]"` in `src/backend`.
- `pip list` on the owner's machine shows `eidos` installed from an old copy under OneDrive. Run tests from
  `src/backend/` here, or reinstall with `pip install -e ".[dev]"` from this folder.
- CI installs the versions in `src/backend/constraints.txt`; an older local install can behave differently. To match:
  `pip install -c constraints.txt -e ".[dev]"` in a virtual environment.
- Run the merge guard from a checkout of `main` or of the pull request's branch: it reads its required checks
  from the working folder.
- The owner wants ideas proposed with an explanation, then decides.
- Some files are not UTF-8 (`src/backend/.env.example`, archived docs). Edit them byte-safely.
- Search by meaning (ADR 0004) keeps its vectors in PostgreSQL (`symbol_embeddings`), but the older summary pipeline
  in `eidos/indexing` still embeds with a hash and keeps it in memory: placeholder, lost on restart, to be replaced.
- Search by meaning is off unless `EIDOS_SEMANTIC_SEARCH=true`; the model (640 MB) downloads on first use into
  `EIDOS_MODELS_DIR`. CI never downloads it: tests use `tests/fake_embedder.py`.
- Changing `EIDOS_SECRET_KEY` makes stored tokens and LLM keys unreadable.
- Declare fixed paths (`/llm-providers/status`) before `/{provider_id}` ones.
- Routes declared as `@router.post("")` redirect a trailing slash: call `/repos`, not `/repos/`.
- On Windows, new Python files must be UTF-8 (a cp1252 dash breaks ruff). Delete temporary scripts.
- Upload endpoints need `python-multipart`.
- After changing routes, models, health rules or settings, run `python tools/docs/gen_reference.py`.
- CodeScene has no pull request gate yet; run its safeguard by hand before committing.
- Parsing uses worker processes: a script that calls the analysis on Windows needs `if __name__ == "__main__":`.
- A blank `pytest -m` expression selects no tests; CI names both sides instead.

## 5. Current state

See [the backlog](../07-management/backlog.md).

## 6. Waiting on the owner

See [still wanted](../07-management/still_wanted_from_team.md).

## 7. Next steps (in order)

The order is in [the backlog](../07-management/backlog.md).

## 8. Session log (newest first)

### 2026-12-24: false findings removed

- Dependency cycles: one finding each (`MC005`; `AR001` removed, `DS001` only within a module), same order every run.
  The search is in `engine/graph/cycles.py`, without recursion.
- Dead code: tests, functions registered by a decorator, overridden methods (`outside_callers.py`,
  `reachability.py`) and React code (`typescript_usage.py`) are no longer reported. This repository: 893 to 177.
- Checked with targeted tests locally; the full backend suite ran only in CI (over an hour here with a busy disk).
- `typescript_parser.py` scores 7.83 in CodeScene: still to split.
- "Who calls X?" and "What does X call?" are answered from the graph, without a model (`usage_questions.py`).
- Scores and gates run the rules once per snapshot (`snapshot_metrics`, migration 006). Changing any file of
  `eidos/engine` measures again by itself.
- Files: `[...path]` routes and JavaScript `packages/` folders were never analysed; now they are. Folders that
  tools fill are not opened (`source_files` in `engine/files.py`): `eidos analyze .` here, 10 minutes to 8 s.
- Review: `await` is no risk, moved code is ignored (`review/moves.py`), tests and new code add nothing to the score.
  On the last 40 changes here: 35 findings per change to 7, "critical" from 25 to 5.
- The worker measures snapshots with today's rules in its spare time (`measure_some`), so the score history is current.
- Next: the top of the backlog's "Now" list.

### 2026-12-18: search by meaning built

- ADR 0004 (proposed), migration `005_meaning` (the `vector` extension and `symbol_embeddings`; a sensitive path),
  `eidos/semantic/`, `GET .../search/meaning`, the worker's spare-time step, Ask, "Find by meaning" on the symbols
  screen. Off by default. The product code scores 11 of 20 on the fixed questions, as measured.
- Mistake caught: tests of a fake model passed because ties fell back to insertion order; fake queries now
  share a topic word with the right answer, and each ordering test was seen to fail when the order was reversed.
- Next: measure on new questions; an index and progress line for large repositories.

### 2026-12-18: complete code map; local demo shut down

- PR 69: the code map draws one circle per file, so large repositories are complete.
- The owner's three local analyses (Karry, Neon Defender, Eidos) were backed up to `E:\eidos-backup-2026-12-18`
  (restore steps in its `README.md`; row counts matched after a trial restore). No Eidos containers or servers run.
- Next: search by meaning.

### 2026-12-17: second front-end pass

- Merged: Markdown as formatted text (`markdown-to-jsx`, approved), the zoomable code map, our own dropdowns,
  branch list and delete dialog, and the findings in
  [review-2](../04-phases/front-end-refactoring/review-2.md).
- Next: search by meaning (backlog).
- Trap: on this machine vitest workers time out under load; run `npx vitest run --maxWorkers=2`.

### 2026-12-17: front-end refactoring started; search by meaning measured

- Plan and status: [front-end refactoring](../04-phases/front-end-refactoring/README.md). All eight phases are built
  and merged. `e2e/screens.spec.ts` audits every screen in both themes and at phone width.
- Next: ask the owner for one package to show Markdown in answers and documents, then search by meaning.
- Seen while photographing: "Where is the job queue?" without a model answers about database migrations.
- The jina code model passes the search test (11 of 20); numbers in the backlog. The owner approved downloading
  both models and their libraries for the test.

### 2026-12-17: search totals and the health comparison

- Search counts and ranks in the database (PR 51).
- Plain `docker compose up` now starts the product (`deploy/.env` sets the profile); CI starts it that way.
- Analyses now save their health findings, so `/health/diff` works with nothing uploaded. A finding about a symbol
  keeps its identity when its line moves. Older snapshots have no findings: analyse them again.

### 2026-12-17: the stack check runs an analysis; sign-in errors fixed

- `tools/ci/stack_smoke.py` now analyses `pallets/markupsafe` through the web app, so CI proves the worker
  container works. It needs the internet.
- Failed GitHub and Google sign-ins no longer answer with the exception's text (PR 49).

### 2026-12-17: analyses are a queue in PostgreSQL

- `POST /repos/{id}/ingest` and webhooks only create a `pending` snapshot. `python -m eidos.worker` runs it
  (`eidos/core/queue.py`, advisory locks, migration `004_queue`). Running the API alone leaves analyses pending.
- Open: the ingestion counters in `/metrics` are per process, so the API no longer sees what the worker did.

### 2026-12-17: the Eidos logo stays

- The owner wants the Eidos **eye** logo (the old `logo.svg`), not Althabet's mark and not the crystal in
  `Eidos.png`, in Althabet's colours, with "developed by Althabet".

### 2026-12-17: Redis, Qdrant, plans and quotas removed (D6 done)

- Eidos needs PostgreSQL only. Migration `003_drop_plans` drops `plans`, `user_subscriptions` and `usage_records`;
  plans an administrator had entered are deleted by it.
- Gone from the API: `/admin/plans`, `/admin/usage`, `/admin/users/{id}/subscription`. Also the unused
  `EIDOS_OPENAI_API_KEY`.

### 2026-12-17: Althabet identity

- Owner: Eidos is a product of their company Althabet; use its logo and colours ([brand](../01-product/brand.md)).
  The source files are on the owner's machine (`D:/althabet-logos/rise/`); only those in use are in the repository.
- The old Eidos logos are deleted (history keeps them).

### 2026-12-17: old app removed; the web app runs in Compose

- `frontend-lite/` is deleted (history keeps it); its logos are in `docs/assets/brand/`.
- `docker compose --profile client up` now serves the web app on :3000. CI starts the stack and signs in through it
  when anything deployed changes (`tools/ci/stack_smoke.py`). It has not been run on the owner's machine.
- Trap: without a profile, Compose starts only the database, Redis and Qdrant.

### 2026-12-17: GitHub and Google sign-in in the web app

- Done: the last [parity](../02-architecture/web-parity.md) row. Next: delete `frontend-lite`.
- The redirect settings now default to the web app (`:3000`); an installation that set them to the API keeps
  getting the token as text.
- Fixed: an OAuth account was found by login name, so whoever took over a freed name or address got the account,
  and a renamed user got a server error. Accounts are now found by the provider's permanent number.
- Not tried with a real GitHub or Google account (needs the owner's OAuth app). Tried with a stand-in.

### 2026-12-17: the graph in the web app

- Done: `/repos/{id}/graph` (types, calls, modules, all; search, heat, path), tried on this repository. Left before
  `frontend-lite` can go: GitHub and Google sign-in.
- Fixed: the edge list was paged without an order, so a page could repeat or skip rows.
- The old page's complexity heat was always empty: it read a field the API does not send.
- The page reads at most 5,000 symbols of a kind and 25,000 links of a type, and says so when it leaves some out.
- Heat figures exist only for methods and constructors; a class or module takes its hottest member's.

### 2026-12-17: provider editing; open `/admin` routes closed

- Fixed: any signed-in user could use `/admin/llm-providers/chat` (and `status`, `models`). Now administrators only.
  Moving a provider's address now drops its stored key.
- Done: edit and test prompt in the web app. Left: GitHub and Google sign-in, the graph.
- Trap: a route under `/admin` is not guarded by its path; add `require_role` and a case in `test_access_control.py`.

### 2026-12-17: risk, trends, model providers

- Done: `/repos/{id}/risk`, `/repos/{id}/trends`, `/admin/providers`. Left: GitHub and Google sign-in, the graph,
  provider editing and test prompt.
- The old radar always showed 0 duplication (it read a field the API does not send).

### 2026-12-17: theme, branch list, sign-in off

- Done: three more rows of [web parity](../02-architecture/web-parity.md). Left: GitHub and Google sign-in, risk
  radar and trends, the graph, model providers.
- Trap: a page that sets no background of its own looks right in headless tests and unreadable inside a dark window.

### 2026-12-17: questions, review and documents in the web app

- Done: `/repos/{id}/ask`, `/review`, `/docs`. Fixed: a plain unified diff was read as no change (risk 0).
- Next: the graph, then light and dark switch, sign-in variants, branch list and model providers
  ([web parity](../02-architecture/web-parity.md)). `frontend-lite` can be deleted only after all of them.

### 2026-12-17: names stay within their language

- Done: a call, import or base class is only matched to a symbol of the same language (JavaScript with TypeScript,
  C with C++), and an import of one word is never matched. On this repository: 74 cross-language links and 55 false
  "unused imports" gone, 86 more calls resolved. Stored analyses keep old links until analysed again.

### 2026-12-17: analysis screens in the web app

- Done: `/repos/{id}/analysis` with dead code, coupling, dependencies, duplication, call cycles and hotspots. A new
  analysis is one function in `src/frontend/src/lib/analyses.ts`.
- Next: fix imports resolving across languages (backlog), then the graph, questions, review and documents.

### 2026-12-17: files and symbols in the web app

- Done: `/repos/{id}/files`, `/symbols` and `/symbol?name=`, tried on the real API. Fixed: asking for an
  overloaded symbol gave a server error.
- Next: dead code, coupling, dependencies, duplication, cycles, hotspots ([web parity](../02-architecture/web-parity.md)).

### 2026-12-17: fast deletes

- Done: every foreign key is indexed (migration `002_fk_indexes`) and deleting a repository or snapshot is one
  statement that the database cascades. **An existing database needs `alembic upgrade head`.**
- Rule: a new foreign key needs an index, and a new cascading relationship needs `passive_deletes=True`.

### 2026-12-17: snapshots in the web app

- Done: list, compare (symbols) and delete at `/repos/{id}/snapshots`; a report can show any finished snapshot.
- Next: index the three foreign keys that make deletes slow (backlog), then files and symbols.

### 2026-12-17: overview and code health in the web app

- Done: `/repos/{id}` shows the newest finished analysis: totals, symbols by kind, the score and the findings.
  Tried against the real API on this repository (451 files).
- Next: snapshots, then files and symbols ([web parity](../02-architecture/web-parity.md)).
- Trap: stop a running preview before `npm run build`, or the build fails.

### 2026-12-16: sign-in `state` check

- Done: GitHub and Google callbacks refuse an answer the browser did not ask for (`eidos/auth/oauth_state.py`).
  Callers that fetched the callback without first opening the login address now get 400.
- Next: the rows of [web parity](../02-architecture/web-parity.md). Sign-in errors still echo exception text.

### 2026-12-16: code health hotspots, new web app

- Done: hotspots split with identical output (PR 25, PR 26). `src/frontend` rebuilt from scratch: sign-in,
  repositories, analysis progress; security decisions in [ADR 0003](../adr/0003-web-app-security.md).
- Next: the rows of [web parity](../02-architecture/web-parity.md). `frontend-lite` goes when all are done.
- Traps: `merge_guard.py` can exit 1 after a successful merge (the local branch switch fails on line-ending
  differences): check the pull request's state. A killed test run can leave `eidos_test` dropped.

### 2026-12-12: detailed docs, redesign plan, formatting, CI gates

- Done: docs filled and checked against code; redesign plan accepted (PR 5); backend formatted (PR 6); CI gates
  and faster CI (PR 7, PR 9); a dead parsing worker now fails the analysis (PR 8).
- Found: the Alembic migration does not run; the Next.js app is a mock-up; several parts are not connected.
- Not done: phase 1 onward of the [plan](../04-phases/redesign-plan.md). Licence not chosen.
- Measured, without coverage, 9,700 symbols: scoring health 11.6 s, importing a snapshot 13 s. Not yet improved.
- Idea offered, not yet answered: list the files that could not be parsed in the results.
- Then: API contract recorded and coverage gate 87 % (PR 11); code moved to `src/` and containers to `deploy/`
  (PR 12); package renamed to `eidos` (PR 13). Phases 0 and 1 of the [plan](../04-phases/redesign-plan.md) are done.
- Then: phase 2, PostgreSQL only: new migration baseline, tests on PostgreSQL, SQLite and demo modes removed.
  Found and fixed: children could be saved before parents; API keys and teams failed with sign-in off.
- Not checked: no container image has been built since the move.
- Phase 3, first part: analysis moved to `eidos.engine`, `eidos analyze <folder>` added. Fixed: a plain call was
  attributed to a method of the same name.
- Added `eidos check` (first version). Positioning has its limits and measurements.
- Design rules now warn; only very high complexity and the security rules are errors. The owner can reverse this.
- Phase 3 done: documentation and review are in the engine, with `eidos docs` and `eidos review`.
- Ran the product locally and fixed what it showed: the server lost stored measurements, re-analysis copied
  unchanged code without them (copying removed), the health score and quality gates counted no findings, C# types
  under `namespace X;` were unqualified, clone fingerprints were never stored, review checked prose as code.
  The owner then chose to weigh the score by project size (2026-12-14); security stays a plain count. Then chose one score everywhere: `engine/rules/scoring.py`.
- 2026-12-16: the health page lists finding counts. Code health, first batch: document generator, diagrams and
  the clean code, complexity and design rules split into small functions, output identical on two projects.
  Method: save every output from a fixed analysis, refactor, compare byte for byte.
  The test database now uses port 55100 locally (Windows reserves 55432): set `EIDOS_TEST_DATABASE_URL`.
- Next: phase 4 (server modules, job queue) or the backlog's accuracy and noise items.

### 2026-12-12: hygiene, access control, docs

- Done: red `main` fixed, build output untracked and merge guard added (PR 2); authorisation holes closed (PR 3);
  docs tree.
- Verified: backend tests, ruff and mypy in CI; CodeScene safeguard passed on the access-control change.
- Not done: formatting, CI gates, module moves, `frontend-lite` removal, hotspot refactoring.
