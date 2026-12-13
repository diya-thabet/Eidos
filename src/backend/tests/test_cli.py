"""`eidos analyze` works on a folder, with no server and no database.

Run as a real process: parsing large folders starts worker processes, which behave differently from
a call inside the test.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

import pytest

from eidos.cli.main import as_text, sort_findings

BACKEND = Path(__file__).resolve().parents[1]

LONG_FUNCTION = "def long_one():\n" + "".join(f"    x{i} = {i}\n" for i in range(60))


def _eidos(*arguments: str) -> subprocess.CompletedProcess[str]:
    environment = {
        **os.environ,
        # the server would refuse this: the command line must not even read it
        "EIDOS_DATABASE_URL": "not-a-database",
        "PYTHONPATH": str(BACKEND),
    }
    return subprocess.run(
        [sys.executable, "-m", "eidos", *arguments],
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
    )


@pytest.fixture(scope="module")
def project(tmp_path_factory) -> Path:
    root = tmp_path_factory.mktemp("project")
    (root / "long.py").write_text(LONG_FUNCTION, encoding="utf-8")
    # enough files to use worker processes
    for number in range(25):
        (root / f"m{number}.py").write_text(f"def f{number}():\n    return {number}\n", "utf-8")
    (root / "requirements.txt").write_text("requests==2.0.0\n", encoding="utf-8")
    return root


def test_json_output_describes_the_folder(project):
    result = _eidos("analyze", str(project), "--json")

    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["files"] == 26
    assert report["symbols"]["method"] + report["symbols"].get("function", 0) == 26
    assert report["dependencies"] == 1
    long_method = [f for f in report["findings"] if f["file"] == "long.py" and f["line"] == 1]
    assert long_method and long_method[0]["rule"] and long_method[0]["severity"]


def test_the_plain_output_is_readable(project):
    result = _eidos("analyze", str(project))

    assert result.returncode == 0, result.stderr
    assert "26 files" in result.stdout
    assert "long.py:1" in result.stdout


def test_a_folder_that_does_not_exist_is_refused(tmp_path):
    result = _eidos("analyze", str(tmp_path / "nowhere"))

    assert result.returncode == 2
    assert "not a folder" in result.stderr
    assert result.stdout == ""


def test_a_finding_about_a_whole_module_names_it_and_comes_after_located_ones():
    findings = [
        {"severity": "error", "rule": "MC003", "file": "", "line": 0, "symbol": "api.deps"},
        {"severity": "error", "rule": "SEC001", "file": "a.py", "line": 3, "symbol": "a.f"},
    ]
    report = {
        "files": 1,
        "symbols": {"method": 1},
        "relationships": 0,
        "dependencies": 0,
        "findings": sort_findings([{**finding, "message": "m"} for finding in findings]),
    }

    lines = as_text(report).splitlines()

    assert "a.py:3" in lines[-2]
    assert "api.deps" in lines[-1] and ":0" not in lines[-1]


def test_the_installed_command_runs(project):
    """CI installs the package; a checkout that was not installed has no command to run."""
    script = shutil.which("eidos", path=sysconfig.get_path("scripts"))
    if script is None:
        pytest.skip("the eidos command is not installed here")

    result = subprocess.run(
        [script, "analyze", str(project)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
    )

    assert result.returncode == 0, result.stderr
    assert "26 files" in result.stdout
