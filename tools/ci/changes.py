#!/usr/bin/env python3
"""Decide whether a change needs the code checks, to keep documentation changes fast.

Reads changed paths from standard input, one per line, and prints ``code=true`` or ``code=false``.
Only paths known to be documentation may skip; anything else, or nothing at all, runs everything.
"""

from __future__ import annotations

import sys


def _is_documentation(path: str) -> bool:
    in_docs_or_root = path.startswith("docs/") or "/" not in path
    return in_docs_or_root and path.endswith(".md")


def needs_code_checks(paths: list[str]) -> bool:
    return not paths or not all(_is_documentation(path) for path in paths)


def main() -> int:
    paths = [line.strip() for line in sys.stdin if line.strip()]
    print(f"code={'true' if needs_code_checks(paths) else 'false'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
