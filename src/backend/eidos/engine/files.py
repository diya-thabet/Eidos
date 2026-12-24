"""Which files of a folder are analysed."""

from __future__ import annotations

import hashlib
import logging
import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# Extensions we index
LANGUAGE_MAP: dict[str, str] = {
    # C#
    ".cs": "csharp",
    ".csx": "csharp",
    ".csproj": "xml",
    ".sln": "solution",
    # Java
    ".java": "java",
    # Python
    ".py": "python",
    ".pyi": "python",
    # TypeScript
    ".ts": "typescript",
    ".tsx": "tsx",
    # Go
    ".go": "go",
    # Rust
    ".rs": "rust",
    # C
    ".c": "c",
    ".h": "c",
    # C++
    ".cpp": "cpp",
    ".cc": "cpp",
    ".cxx": "cpp",
    ".hpp": "cpp",
    ".hxx": "cpp",
    # Config / data
    ".json": "json",
    ".xml": "xml",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".md": "markdown",
    ".sql": "sql",
    ".config": "xml",
    ".props": "xml",
    ".targets": "xml",
}

# Folders that tools fill
SKIP_DIRS = {
    ".git",
    ".gradle",
    ".next",
    ".nuxt",
    ".svelte-kit",
    ".tox",
    ".vs",
    "TestResults",
    "__pycache__",
    "artifacts",
    "bin",
    "node_modules",
    "obj",
}
# In a virtual environment, and in caches and Cargo's `target`: folders that say they are generated
_GENERATED = ("pyvenv.cfg", "CACHEDIR.TAG")

# Max single file size to index (1 MB)
MAX_FILE_SIZE = 1_048_576


def detect_language(path: str) -> str | None:
    ext = os.path.splitext(path)[1].lower()
    return LANGUAGE_MAP.get(ext)


def hash_file(filepath: Path) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_source(folder: Path) -> bool:
    if folder.name in SKIP_DIRS or any((folder / marker).exists() for marker in _GENERATED):
        return False
    # NuGet downloads into `packages`, where JavaScript projects keep their own source
    return folder.name != "packages" or next(folder.glob("*/*.nupkg"), None) is None


def _is_inside(path: Path, root: Path) -> bool:
    """False for a link that leads out of the repository."""
    if path.resolve().is_relative_to(root):
        return True
    logger.warning("Skipping a file outside the repository: %s", path)
    return False


def _record(path: Path, repo_dir: Path) -> dict[str, Any] | None:
    """What is kept of a file, or None if it is not analysed."""
    language = detect_language(path.name)
    if language is None:
        return None
    try:
        size = path.stat().st_size
    except OSError:
        return None
    if size > MAX_FILE_SIZE or size == 0:
        return None
    return {
        "path": path.relative_to(repo_dir).as_posix(),
        "language": language,
        "hash": hash_file(path),
        "size_bytes": size,
    }


def source_files(repo_dir: Path) -> Iterator[Path]:
    """Every file of the repository itself. Folders left out are not even opened."""
    resolved_root = repo_dir.resolve()
    for root, dirs, files in os.walk(repo_dir):
        folder = Path(root)
        dirs[:] = [name for name in dirs if _is_source(folder / name)]
        for name in files:
            if _is_inside(folder / name, resolved_root):
                yield folder / name


def scan_files(repo_dir: Path) -> list[dict[str, Any]]:
    """Walk the repo and return file metadata for indexable files."""
    records = (_record(path, repo_dir) for path in source_files(repo_dir))
    results = [record for record in records if record]
    logger.info("Scanned %d indexable files in %s", len(results), repo_dir)
    return results
