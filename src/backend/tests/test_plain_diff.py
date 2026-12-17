"""
A plain unified diff (``diff -u``, or a patch pasted without Git's header) is read like a Git one.

It was read as no change at all, so a review of it reported risk 0.
"""

from eidos.engine.review.diff_parser import parse_unified_diff

HUNK = "@@ -1,2 +1,2 @@\n x = 1\n-y = 2\n+y = 3\n"


def _summary(diff: str):
    return [(f.path, f.is_new, f.is_deleted, len(f.hunks)) for f in parse_unified_diff(diff)]


def test_two_files_without_git_headers():
    diff = (
        f"--- a/one.py\n+++ b/one.py\n{HUNK}--- two.py\t2026-01-01\n+++ two.py\t2026-01-02\n{HUNK}"
    )

    assert _summary(diff) == [("one.py", False, False, 1), ("two.py", False, False, 1)]


def test_a_new_and_a_removed_file():
    diff = (
        "--- /dev/null\n+++ b/new.py\n@@ -0,0 +1 @@\n+a = 1\n"
        "--- a/old.py\n+++ /dev/null\n@@ -1 +0,0 @@\n-a = 1\n"
    )

    assert _summary(diff) == [("new.py", True, False, 1), ("old.py", False, True, 1)]


def test_removed_and_added_lines_that_look_like_headers_stay_lines():
    diff = "--- a/q.sql\n+++ b/q.sql\n@@ -1,2 +1,2 @@\n--- old comment\n+++ new comment\n"

    assert [name for name, *_ in _summary(diff)] == ["q.sql"]


def test_a_git_diff_is_unchanged():
    diff = f"diff --git a/one.py b/one.py\n--- a/one.py\n+++ b/one.py\n{HUNK}"

    assert _summary(diff) == [("one.py", False, False, 1)]


def test_text_that_is_no_diff_has_no_files():
    assert _summary("please look at this\n--- \nthanks") == []
