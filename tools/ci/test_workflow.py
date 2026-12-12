"""The workflow and the merge guard must name the same checks."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")


def _job_names() -> set[str]:
    jobs = WORKFLOW.split("\njobs:\n", 1)[1]
    return set(re.findall(r"^  ([A-Za-z0-9_-]+):$", jobs, re.MULTILINE))


def test_every_required_check_is_a_job() -> None:
    settings = json.loads((ROOT / "tools" / "ci" / "merge_guard.json").read_text(encoding="utf-8"))
    assert set(settings["required_checks"]) <= _job_names()


def test_actions_are_pinned_to_a_commit() -> None:
    used = re.findall(r"uses:\s*(\S+)", WORKFLOW)
    assert used
    assert all(re.search(r"@[0-9a-f]{40}$", action) for action in used), used


def test_the_change_filter_sees_both_sides_of_a_rename() -> None:
    assert "git diff --name-only --no-renames" in WORKFLOW
