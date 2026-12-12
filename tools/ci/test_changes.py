"""Only a change made purely of documentation may skip the code checks."""

from __future__ import annotations

import unittest

import changes


class NeedsCodeChecksTests(unittest.TestCase):
    def test_documentation_only_skips_them(self) -> None:
        self.assertFalse(changes.needs_code_checks(["docs/README.md", "README.md", "CLAUDE.md"]))

    def test_one_code_file_among_docs_runs_them(self) -> None:
        self.assertTrue(changes.needs_code_checks(["docs/README.md", "backend/app/main.py"]))

    def test_anything_not_known_to_be_documentation_runs_them(self) -> None:
        for path in (
            "backend/pyproject.toml",
            ".github/workflows/ci.yml",
            "tools/docs/gen_reference.py",
            "docs/tool.py",
            "frontend/package.json",
        ):
            self.assertTrue(changes.needs_code_checks([path]), path)

    def test_an_empty_list_runs_them(self) -> None:
        self.assertTrue(changes.needs_code_checks([]))
