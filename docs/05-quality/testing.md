---
title: "Testing"
area: quality
tags: [quality]
source: "archive, checked against the code on 2026-12-12"
status: live
last_updated: 2026-12-12
---

# Testing

| Level | Where | Runs |
|---|---|---|
| Unit and API tests | `src/backend/tests` | CI, every pull request |
| Access control | `tests/test_access_control.py` | CI; calls every repository route without access |
| Generated docs are current | `tests/test_docs_reference.py` | CI |
| Merge guard | `tools/ci/test_merge_guard.py` | locally |
| Frontend | none yet | |

Line and branch coverage of `src/backend/eidos` was 91 % on 2026-12-12; CI requires 87 %. The full suite takes
about ten minutes on the owner's machine and about five in CI.

## Commands (from `src/backend/`)

```bash
pytest
pytest tests/test_search.py -v
pytest --cov=eidos --cov-report=term-missing
pytest --cov=eidos --cov-report=json:coverage.json   # upload to the coverage endpoint
```

## How the tests are built

- Tests run on PostgreSQL. Start it with `docker compose -f deploy/docker-compose.test.yml up -d` from the
  repository root. `EIDOS_TEST_DATABASE_URL` points elsewhere; its database name must contain `test`, because the
  tests empty it.
- Each parallel worker has its own database. The schema is created once; tables are emptied between tests.
- API tests override `get_db` and mock `run_ingestion` so nothing is cloned.
- To seed data for an API test, use `override_get_db()` so the API sees the same session factory.
- Parser tests keep source samples as byte strings in the test file.

## API contract

`src/backend/api-contract.json` records every endpoint's parameters, bodies and response shapes. A test fails when they
change. If the change is meant, run `python -m tests.api_contract` from `src/backend/` and commit the file.

## Pipeline gates

| Check | Covers |
|---|---|
| `lint-and-test` | ruff lint and format, mypy, repository tool tests, documentation links, backend tests with coverage |
| `security` | secrets in the new commits (gitleaks), known vulnerabilities in pinned dependencies (pip-audit) |

A pull request that only changes documentation skips the code checks; the documentation link check, the
generated-page test and the security job still run. Pushes to `main` always run everything.

Tests marked `downloads` clone real projects from GitHub. On a pull request CI runs them only when the analysis
code, its dependencies or the pipeline change. Skip them locally with `pytest -m "not downloads"`.

CI runs the tests in parallel. Locally, `pytest -n 4` does the same and uses more memory.

The merge guard requires both. Versions are pinned in `src/backend/constraints.txt`; to match CI, install with
`pip install -c constraints.txt -e ".[dev]"`.

## For each new endpoint

Success, not found, bad input, empty data, and no permission.
