"""`eidos review`: what a change puts at risk, with no server and no database."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from eidos.cli.main import main

BEFORE = """def check(amount):
    if amount is None:
        raise ValueError("amount")
    return amount


def pay(amount):
    return check(amount)


def untouched():
    return 1
"""

# the validation is gone: two lines removed from `check`
AFTER = BEFORE.replace('    if amount is None:\n        raise ValueError("amount")\n', "")


def _git(folder: Path, *arguments: str) -> None:
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run(["git", "-C", str(folder), *identity, *arguments], check=True)


@pytest.fixture
def repository(tmp_path) -> Path:
    (tmp_path / "shop.py").write_text(BEFORE, encoding="utf-8")
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "first")
    (tmp_path / "shop.py").write_text(AFTER, encoding="utf-8")
    return tmp_path


def _review(capsys, *arguments: str) -> tuple[int, dict]:
    code = main(["review", *arguments, "--json"])
    return code, json.loads(capsys.readouterr().out)


def test_the_changed_function_and_its_caller_are_reported(repository, capsys):
    code, report = _review(capsys, str(repository))

    assert code == 0
    assert [s["fq_name"] for s in report["changed_symbols"]] == ["shop.check"]
    assert [s["fq_name"] for s in report["impacted_symbols"]] == ["shop.pay"]
    assert any(f["file_path"] == "shop.py" for f in report["findings"])


def test_committed_changes_are_compared_with_the_base_branch(repository, capsys):
    _git(repository, "switch", "-q", "-c", "work")
    _git(repository, "commit", "-q", "-am", "drop the check")

    _, report = _review(capsys, str(repository), "--base", "main")

    assert [s["fq_name"] for s in report["changed_symbols"]] == ["shop.check"]


def test_a_folder_inside_the_repository_uses_its_own_paths(repository, capsys):
    package = repository / "pkg"
    package.mkdir()
    (package / "m.py").write_text(BEFORE, encoding="utf-8")
    _git(repository, "add", "-A")
    _git(repository, "commit", "-q", "-m", "second")
    (package / "m.py").write_text(AFTER, encoding="utf-8")

    _, report = _review(capsys, str(package))

    assert report["files_changed"] == ["m.py"]


def test_a_patch_file_can_be_given(repository, capsys, tmp_path_factory):
    patch = tmp_path_factory.mktemp("patch") / "change.diff"
    patch.write_bytes(
        subprocess.run(
            ["git", "-C", str(repository), "diff"], check=True, capture_output=True
        ).stdout
    )

    _, report = _review(capsys, str(repository), "--diff", str(patch))

    assert [s["fq_name"] for s in report["changed_symbols"]] == ["shop.check"]


def test_the_plain_output_names_the_risk_and_who_may_break(repository, capsys):
    assert main(["review", str(repository)]) == 0

    out = capsys.readouterr().out
    assert "risk:" in out
    assert "shop.pay" in out


def test_it_can_fail_a_build_from_a_chosen_level(repository):
    assert main(["review", str(repository), "--fail-on", "low"]) == 1
    assert main(["review", str(repository), "--fail-on", "critical"]) == 0


def test_no_change_is_no_risk(repository, capsys):
    _git(repository, "commit", "-q", "-am", "done")

    code, report = _review(capsys, str(repository))

    assert code == 0
    assert report["files_changed"] == [] and report["risk_level"] == "low"


def test_a_folder_that_is_not_a_repository_is_refused(tmp_path, capsys):
    with pytest.raises(SystemExit) as refused:
        main(["review", str(tmp_path)])

    assert refused.value.code == 2
    assert "git" in capsys.readouterr().err


def test_a_new_file_not_yet_known_to_git_is_reviewed_too(repository, capsys):
    (repository / "extra.py").write_text("def added():\n    return 1\n", encoding="utf-8")

    _, report = _review(capsys, str(repository))

    assert "extra.py" in report["files_changed"]
    assert "extra.added" in [s["fq_name"] for s in report["changed_symbols"]]


def test_a_deleted_function_is_reported_with_those_who_still_call_it(repository, capsys):
    source = BEFORE[BEFORE.index("def pay(") :]
    (repository / "shop.py").write_text(source, encoding="utf-8")

    _, report = _review(capsys, str(repository))

    changed = {s["fq_name"]: s["change_type"] for s in report["changed_symbols"]}
    assert changed == {"shop.check": "deleted"}
    assert [s["fq_name"] for s in report["impacted_symbols"]] == ["shop.pay"]


def test_a_rename_that_misses_a_caller_names_that_caller(repository, capsys):
    source = BEFORE.replace("def check(", "def verify(")
    (repository / "shop.py").write_text(source, encoding="utf-8")

    _, report = _review(capsys, str(repository))

    changed = {s["fq_name"]: s["change_type"] for s in report["changed_symbols"]}
    assert changed["shop.check"] == "deleted" and changed["shop.verify"] == "added"
    assert "shop.pay" in [s["fq_name"] for s in report["impacted_symbols"]]


def test_a_deleted_file_is_followed_too(repository, capsys):
    (repository / "use.py").write_text(
        "from shop import check\n\n\ndef use():\n    check(1)\n", encoding="utf-8"
    )
    _git(repository, "add", "-A")
    _git(repository, "commit", "-q", "-m", "use it")
    (repository / "shop.py").unlink()

    _, report = _review(capsys, str(repository))

    assert "shop.check" in [s["fq_name"] for s in report["changed_symbols"]]
    assert "use.use" in [s["fq_name"] for s in report["impacted_symbols"]]


def test_the_pages_eidos_wrote_are_not_reviewed_as_a_change(repository, capsys):
    _git(repository, "commit", "-q", "-am", "done")
    main(["docs", str(repository)])
    capsys.readouterr()

    _, report = _review(capsys, str(repository))

    assert report["files_changed"] == []
