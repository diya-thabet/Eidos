"""Every source file is read, and nothing that a tool generated or downloaded."""

from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import patch

import pytest

from eidos.engine.dependency_parser import scan_dependencies
from eidos.engine.files import scan_files


def _write(root: Path, *paths: str) -> None:
    for path in paths:
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text("x = 1\n", encoding="utf-8")


def _scanned(root: Path) -> set[str]:
    return {each["path"] for each in scan_files(root)}


@pytest.mark.parametrize(
    "path",
    [
        "app/api/[...path]/route.ts",
        "app/[[...slug]]/page.tsx",
        "src/a..b.py",
        "packages/core/index.ts",
        "packages/one.py",
        ".github/workflows/ci.yml",
        "build/make.py",
    ],
)
def test_source_is_read(tmp_path: Path, path: str) -> None:
    _write(tmp_path, path)

    assert _scanned(tmp_path) == {path}


@pytest.mark.parametrize(
    "folder",
    [".git", "node_modules", "bin", "obj", ".next", ".nuxt", ".svelte-kit", ".tox", "__pycache__"],
)
def test_folders_that_tools_fill_are_not(tmp_path: Path, folder: str) -> None:
    _write(tmp_path, f"web/{folder}/deep/made.ts", "web/mine.ts")

    assert _scanned(tmp_path) == {"web/mine.ts"}


@pytest.mark.parametrize("marker", ["pyvenv.cfg", "CACHEDIR.TAG"])
def test_folders_that_say_they_are_generated_are_not(tmp_path: Path, marker: str) -> None:
    """A virtual environment or Cargo's `target`, whatever its name."""
    _write(tmp_path, f"anything/{marker}", "anything/lib/made.py", "mine.py")

    assert _scanned(tmp_path) == {"mine.py"}


def test_a_marker_in_the_repository_itself_does_not_hide_it(tmp_path: Path) -> None:
    _write(tmp_path, "CACHEDIR.TAG", "mine.py")

    assert _scanned(tmp_path) == {"mine.py"}


def test_downloaded_nuget_packages_are_not_read(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "packages/Newtonsoft.Json.13.0.1/Newtonsoft.Json.13.0.1.nupkg",
        "packages/Newtonsoft.Json.13.0.1/lib/doc.xml",
        "Shop.cs",
    )

    assert _scanned(tmp_path) == {"Shop.cs"}


def test_needs_are_read_without_opening_what_was_installed(tmp_path: Path) -> None:
    installed = tmp_path / "node_modules" / "left-pad"
    _write(
        tmp_path, "node_modules/left-pad/index.ts", "requirements.txt", "vendor/requirements.txt"
    )
    (installed / "package.json").write_text('{"dependencies": {"x": "1"}}', encoding="utf-8")
    (tmp_path / "requirements.txt").write_text("requests\n", encoding="utf-8")
    (tmp_path / "vendor" / "requirements.txt").write_text("theirs\n", encoding="utf-8")

    with patch.object(os, "scandir", wraps=os.scandir) as opened:
        found = scan_dependencies(tmp_path)

    assert [each.name for each in found] == ["requests"]
    assert not [call for call in opened.call_args_list if "node_modules" in str(call.args[0])]
