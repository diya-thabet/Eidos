"""A review names what is risky, not everything that changed."""

from __future__ import annotations

import pytest

from eidos.engine.graph.graph_builder import CodeGraph
from eidos.engine.review.heuristics import detect_concurrency_risk
from eidos.engine.review.impact import compute_risk_score
from eidos.engine.review.index import index_of
from eidos.engine.review.models import ChangedSymbol, DiffHunk, DiffLine, FileDiff, ReviewReport
from eidos.engine.review.review import review


def _review(*files: tuple[str, list[str]]) -> ReviewReport:
    """Each file: its path, and its changed lines with their + or -."""
    diff = "".join(
        f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n@@ -1,9 +1,9 @@\n"
        + "".join(f"{line}\n" for line in lines)
        for path, lines in files
    )
    return review(diff, index_of(CodeGraph()))


def _found(*files: tuple[str, list[str]]) -> list[str]:
    return [finding.category.value for finding in _review(*files).findings]


def _added(line: str) -> FileDiff:
    changed = DiffLine(number=1, old_number=0, content=line, is_added=True)
    return FileDiff(path="a.py", hunks=[DiffHunk(1, 1, 1, 1, [changed])])


@pytest.mark.parametrize(
    "line",
    [
        "    await db.commit()",
        "async def load(db):",
        "public async Task<int> Load()",
        "# the lock on the door",
        "block = blocked",
        "static readonly Regex Name = new();",
        "private static final int LIMIT = 3;",
    ],
)
def test_ordinary_code_is_no_concurrency_risk(line: str) -> None:
    assert detect_concurrency_risk(_added(line)) == []


@pytest.mark.parametrize(
    "line",
    [
        "lock (_gate) {",
        "_lock = threading.Lock()",
        "worker = threading.Thread(target=run)",
        "asyncio.create_task(refresh())",
        "await asyncio.gather(*calls)",
        "Task.Run(() => Save());",
        "public synchronized void add() {",
        "static int count = 0;",
        "var seen = new ConcurrentDictionary<int, int>();",
        "go refresh()",
        "let shared = Mutex::new(0);",
    ],
)
def test_shared_state_and_parallel_work_are(line: str) -> None:
    assert len(detect_concurrency_risk(_added(line))) == 1


GUARDED = [
    "    if (user == null) {",
    "        throw new ArgumentException();",
    "    }",
    "    Save(user);",
]


def _marked(sign: str, lines: list[str]) -> list[str]:
    return [sign + line for line in lines]


def test_code_moved_to_another_file_lost_no_check() -> None:
    moved = _found(("a.cs", _marked("-", GUARDED)), ("b.cs", _marked("+", GUARDED)))

    assert moved == []


def test_code_indented_differently_lost_no_check() -> None:
    deeper = ["    " + line for line in GUARDED]

    assert _found(("a.cs", _marked("-", GUARDED) + _marked("+", deeper))) == []


def test_a_removed_check_is_found_though_the_same_line_is_added_elsewhere() -> None:
    line = "    if (user == null) {"

    found = _found(("a.cs", ["-" + line, " x", "-old();"]), ("b.cs", ["+" + line, "+other();"]))

    assert "removed_null_check" in found


def test_a_test_is_judged_only_by_checks_and_secrets_it_changes() -> None:
    lines = [
        "-    return 1",
        "+    return 2",
        "+    asyncio.create_task(run())",
        "-    assert total == 3",
    ]

    assert _found(("tests/test_cart.py", lines)) == ["removed_validation"]


def _changed(path: str, kind: str = "modified") -> ChangedSymbol:
    return ChangedSymbol(path, "method", path, 1, 2, change_type=kind)


def test_the_score_tells_a_small_change_from_a_large_one() -> None:
    few, some, many = (
        compute_risk_score([_changed("a.py")] * n, [], n, n // 4)[0] for n in (4, 12, 40)
    )

    assert few < some < many < 100


def test_changed_tests_and_new_code_add_no_risk() -> None:
    harmless = [_changed("tests/test_a.py")] * 30 + [_changed("a.py", "added")] * 30

    assert compute_risk_score(harmless, [], 0, 0) == (0, "low")
