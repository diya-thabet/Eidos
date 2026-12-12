---
title: "Testing"
area: quality
tags: [quality]
source: "code as of 2026-12-12"
status: live
last_updated: 2026-12-12
---

# Testing

| Level | Where | Runs |
|---|---|---|
| Unit and API tests | `backend/tests` | CI, every pull request |
| Access control | `backend/tests/test_access_control.py` | CI; calls every repository route without access |
| Merge guard | `tools/ci/test_merge_guard.py` | locally |
| Frontend | none yet | |

Line and branch coverage of `backend/app` was 91 % on 2026-12-12; CI only requires 60 %. The gate will be raised.
The full suite takes about ten minutes on the owner's machine and about five in CI.
