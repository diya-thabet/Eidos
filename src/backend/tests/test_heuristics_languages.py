"""A removed guard is noticed however the language writes it."""

from __future__ import annotations

import pytest

from eidos.engine.review.diff_parser import parse_unified_diff
from eidos.engine.review.heuristics import run_all_heuristics
from eidos.engine.review.models import FindingCategory

GUARDS = {
    "a.py": 'raise ValueError("amount")',
    "b.py": "if user is None:",
    "c.ts": "throw new TypeError('amount');",
    "d.ts": "if (user === undefined) return;",
    "e.go": "if err != nil {",
    "F.java": 'throw new IllegalArgumentException("amount");',
    "g.rs": 'ensure!(amount > 0, "amount");',
}
NOT_GUARDS = {
    "a.py": "total = amount + 1",
    "c.ts": "const items = list.map(render);",
    "e.go": 'fmt.Println("nil")',
}


def _categories(path: str, removed: str) -> set[FindingCategory]:
    header = f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n"
    diff = f"{header}@@ -1,2 +1,1 @@\n x\n-{removed}\n"
    return {finding.category for finding in run_all_heuristics(parse_unified_diff(diff)[0])}


@pytest.mark.parametrize("path", GUARDS)
def test_a_removed_guard_is_reported(path):
    found = _categories(path, GUARDS[path])

    assert found & {FindingCategory.REMOVED_VALIDATION, FindingCategory.REMOVED_NULL_CHECK}


@pytest.mark.parametrize("path", NOT_GUARDS)
def test_an_ordinary_removed_line_is_not(path):
    found = _categories(path, NOT_GUARDS[path])

    assert not found & {FindingCategory.REMOVED_VALIDATION, FindingCategory.REMOVED_NULL_CHECK}
