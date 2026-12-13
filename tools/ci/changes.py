#!/usr/bin/env python3
"""Decide whether a change needs the code checks, to keep documentation changes fast.

Reads changed paths from standard input, one per line, and prints ``code=`` and ``downloads=``, each true or false.
Only paths known to be documentation may skip; anything else, or nothing at all, runs everything.
"""

from __future__ import annotations

import sys


def _is_documentation(path: str) -> bool:
    in_docs_or_root = path.startswith("docs/") or "/" not in path
    return in_docs_or_root and path.endswith(".md")


# What the download tests exercise, or what could change how they run.
_DOWNLOAD_TEST_TRIGGERS = (
    "src/backend/eidos/analysis/",
    "src/backend/eidos/engine/",
    "src/backend/eidos/core/ingestion.py",
    "src/backend/constraints.txt",
    "src/backend/pyproject.toml",
    "src/backend/tests/test_deep_languages.py",
    "src/backend/tests/test_multilang_e2e.py",
    "src/backend/tests/test_real_repo_e2e.py",
    ".github/workflows/",
    "tools/ci/",
)


def needs_download_tests(paths: list[str]) -> bool:
    return not paths or any(path.startswith(_DOWNLOAD_TEST_TRIGGERS) for path in paths)


def needs_code_checks(paths: list[str]) -> bool:
    return not paths or not all(_is_documentation(path) for path in paths)


def main() -> int:
    paths = [line.strip() for line in sys.stdin if line.strip()]
    print(f"code={'true' if needs_code_checks(paths) else 'false'}")
    print(f"downloads={'true' if needs_download_tests(paths) else 'false'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
