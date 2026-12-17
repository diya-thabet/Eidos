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
            "src/frontend/openapi.json",
        ):
            self.assertTrue(changes.needs_code_checks([path]), path)

    def test_an_empty_list_runs_them(self) -> None:
        self.assertTrue(changes.needs_code_checks([]))


class WebAppTests(unittest.TestCase):
    def test_a_web_only_change_skips_the_python_checks_and_runs_the_web_checks(self) -> None:
        paths = ["src/frontend/src/app/page.tsx", "src/frontend/package.json", "docs/a.md"]
        self.assertFalse(changes.needs_code_checks(paths))
        self.assertTrue(changes.needs_web_checks(paths))

    def test_the_api_description_and_the_pipeline_run_the_web_checks(self) -> None:
        for path in ("src/frontend/openapi.json", ".github/workflows/ci.yml", "tools/ci/changes.py"):
            self.assertTrue(changes.needs_web_checks([path]), path)

    def test_a_backend_change_skips_them(self) -> None:
        self.assertFalse(changes.needs_web_checks(["src/backend/eidos/main.py", "docs/a.md"]))

    def test_an_empty_list_runs_them(self) -> None:
        self.assertTrue(changes.needs_web_checks([]))


class StackTests(unittest.TestCase):
    def test_what_is_deployed_starts_the_whole_stack(self) -> None:
        for path in (
            "deploy/docker-compose.yml",
            "src/backend/Dockerfile",
            "src/frontend/Dockerfile",
            "src/backend/alembic/versions/003_x.py",
            "tools/ci/stack_smoke.py",
            ".github/workflows/ci.yml",
        ):
            self.assertTrue(changes.needs_stack_check([path]), path)

    def test_ordinary_code_does_not_so_pull_requests_stay_fast(self) -> None:
        paths = ["src/backend/eidos/main.py", "src/frontend/src/app/page.tsx", "docs/a.md"]
        self.assertFalse(changes.needs_stack_check(paths))

    def test_an_empty_list_does(self) -> None:
        self.assertTrue(changes.needs_stack_check([]))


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
