"""Prose is not code: a sentence that quotes code is no risk."""

from __future__ import annotations

from eidos.engine.review.heuristics import run_all_heuristics
from eidos.engine.review.models import DiffHunk, DiffLine, FileDiff

LINE = "asyncio.create_task(send(api_key))"


def _findings(path: str) -> set[str]:
    added = DiffLine(number=1, old_number=0, content=LINE, is_added=True, after=1)
    hunk = DiffHunk(old_start=1, old_count=0, new_start=1, new_count=1, lines=[added])
    return {f.category.value for f in run_all_heuristics(FileDiff(path=path, hunks=[hunk]))}


def test_code_gets_every_check():
    assert len(_findings("shop.py")) >= 2


def test_documentation_gets_none():
    assert _findings("docs/notes.md") == set()


def test_configuration_is_still_checked_for_secrets():
    assert _findings("deploy.yaml") == {"security_sensitive"}
