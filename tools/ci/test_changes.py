"""Only a change made purely of documentation may skip the code checks."""

from __future__ import annotations

import unittest

import changes


class NeedsCodeChecksTests(unittest.TestCase):
    def test_documentation_only_skips_them(self) -> None:
        self.assertFalse(changes.needs_code_checks(["docs/README.md", "README.md", "CLAUDE.md"]))

    def test_one_code_file_among_docs_runs_them(self) -> None:
        self.assertTrue(changes.needs_code_checks(["docs/README.md", "src/backend/eidos/main.py"]))

    def test_anything_not_known_to_be_documentation_runs_them(self) -> None:
        for path in (
            "src/backend/pyproject.toml",
            ".github/workflows/ci.yml",
            "tools/docs/gen_reference.py",
            "docs/tool.py",
            "src/frontend/package.json",
        ):
            self.assertTrue(changes.needs_code_checks([path]), path)

    def test_an_empty_list_runs_them(self) -> None:
        self.assertTrue(changes.needs_code_checks([]))


class NeedsDownloadTestsTests(unittest.TestCase):
    def test_analysis_code_its_dependencies_and_the_pipeline_run_them(self) -> None:
        for path in (
            "src/backend/eidos/analysis/python_parser.py",
            "src/backend/eidos/engine/languages/python_parser.py",
            "src/backend/eidos/engine/analyze.py",
            "src/backend/eidos/core/ingestion.py",
            "src/backend/constraints.txt",
            "src/backend/pyproject.toml",
            "src/backend/tests/test_deep_languages.py",
            ".github/workflows/ci.yml",
            "tools/ci/changes.py",
        ):
            self.assertTrue(changes.needs_download_tests(["docs/a.md", path]), path)

    def test_other_changes_skip_them(self) -> None:
        paths = ["src/backend/eidos/api/repos.py", "src/backend/tests/test_search.py", "docs/README.md"]
        self.assertFalse(changes.needs_download_tests(paths))

    def test_an_empty_list_runs_them(self) -> None:
        self.assertTrue(changes.needs_download_tests([]))
