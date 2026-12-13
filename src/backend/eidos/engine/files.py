"""Which files of a folder are analysed."""

from __future__ import annotations

import hashlib
import logging
import os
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

# Skip these directories
SKIP_DIRS = {".git", "bin", "obj", "node_modules", ".vs", "packages", "TestResults", "artifacts"}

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


def scan_files(repo_dir: Path) -> list[dict[str, Any]]:
    """Walk the repo and return file metadata for indexable files."""
    results: list[dict[str, Any]] = []
    resolved_root = repo_dir.resolve()
    for root, dirs, files in os.walk(repo_dir):
        # Prune skipped directories in-place
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            filepath = Path(root) / name
            # Path traversal protection: ensure file is inside repo_dir
            try:
                filepath.resolve().relative_to(resolved_root)
            except ValueError:
                logger.warning("Skipping path-traversal attempt: %s", filepath)
                continue
            rel_path = filepath.relative_to(repo_dir).as_posix()
            if ".." in rel_path:
                logger.warning("Skipping suspicious relative path: %s", rel_path)
                continue
            lang = detect_language(name)
            if lang is None:
                continue
            try:
                size = filepath.stat().st_size
            except OSError:
                continue
            if size > MAX_FILE_SIZE or size == 0:
                continue
            results.append(
                {
                    "path": rel_path,
                    "language": lang,
                    "hash": hash_file(filepath),
                    "size_bytes": size,
                }
            )
    logger.info("Scanned %d indexable files in %s", len(results), repo_dir)
    return results
