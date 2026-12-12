"""The workflow and the merge guard must name the same checks."""

from __future__ import annotations

import json
import re
from pathlib import Path

import changes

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


def test_every_test_that_clones_from_github_is_marked() -> None:
    cloning = [
        path
        for path in (ROOT / "src" / "backend" / "tests").glob("test_*.py")
        if "github.com/" in (text := path.read_text(encoding="utf-8", errors="replace"))
        and ("clone_repo(" in text or '"clone"' in text)
    ]
    assert cloning
    unmarked = [
        path.name
        for path in cloning
        if "pytestmark = pytest.mark.downloads" not in path.read_text(encoding="utf-8", errors="replace")
    ]
    assert not unmarked


def test_running_everything_uses_an_expression_that_selects_every_test() -> None:
    # A blank -m expression deselects all tests, so the "run everything" branch must name both.
    assert "&& 'downloads or not downloads' || 'not downloads'" in WORKFLOW


def test_every_download_test_trigger_exists() -> None:
    """A moved or renamed path would otherwise stop running the download tests without a word."""
    missing = [path for path in changes._DOWNLOAD_TEST_TRIGGERS if not (ROOT / path).exists()]
    assert not missing


def test_a_change_to_a_migration_needs_the_owner() -> None:
    import merge_guard

    paths = ["src/backend/alembic/versions/002_example.py"]
    assert merge_guard.sensitive_files(paths) == paths
