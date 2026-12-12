"""The merge guard refuses red, incomplete, unconfigured or unapproved sensitive pull requests."""
from __future__ import annotations

import unittest
from unittest import mock

import merge_guard

REQUIRED = ("build", "tests", "security")


def checks(**overrides: str) -> list[dict[str, str]]:
    return [{"name": name, "state": overrides.get(name, "SUCCESS")} for name in REQUIRED]


@mock.patch.object(merge_guard, "REQUIRED_CHECKS", REQUIRED)
class EvaluateChecksTests(unittest.TestCase):
    def test_all_required_green_passes(self) -> None:
        self.assertEqual(merge_guard.evaluate_checks(checks()), ("pass", []))

    def test_one_failed_check_fails(self) -> None:
        self.assertEqual(merge_guard.evaluate_checks(checks(security="FAILURE")), ("fail", ["security: FAILURE"]))

    def test_a_missing_or_running_check_is_pending(self) -> None:
        self.assertEqual(merge_guard.evaluate_checks(checks()[1:])[0], "pending")
        self.assertEqual(merge_guard.evaluate_checks(checks(tests="IN_PROGRESS"))[0], "pending")

    def test_a_failing_optional_check_and_a_failed_rerun_block(self) -> None:
        for extra in ("lint", "build"):
            self.assertEqual(merge_guard.evaluate_checks([*checks(), {"name": extra, "state": "FAILURE"}])[0], "fail")


class GuardTests(unittest.TestCase):
    def test_pending_exit_code_is_parsed_and_an_unknown_error_fails_closed(self) -> None:
        self.assertEqual(merge_guard.parse_checks(8, '[{"name":"a","state":"QUEUED"}]', "")[0]["state"], "QUEUED")
        self.assertEqual(merge_guard.parse_checks(1, "", "no checks reported on the branch"), [])
        with self.assertRaises(RuntimeError):
            merge_guard.parse_checks(4, "", "HTTP 401")

    @mock.patch.object(merge_guard, "REQUIRED_CHECKS", ())
    def test_without_configured_checks_nothing_is_merged(self) -> None:
        with mock.patch.object(merge_guard, "gh") as gh:
            self.assertEqual(merge_guard.main(["1", "--owner-approved"]), 1)
        gh.assert_not_called()

    @mock.patch.object(merge_guard, "REQUIRED_CHECKS", REQUIRED)
    def test_a_sensitive_change_needs_the_owner(self) -> None:
        files = '{"files":[{"path":".github/workflows/ci.yml"}]}'
        with mock.patch.object(merge_guard, "SENSITIVE_PATTERNS", (".github/workflows/*",)), \
                mock.patch.object(merge_guard, "gh", return_value=files):
            self.assertEqual(merge_guard.main(["1"]), 3)


if __name__ == "__main__":
    unittest.main()
