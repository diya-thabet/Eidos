"""A large project is not worse than a small one for having more of the same."""

from __future__ import annotations

import pytest

from eidos.engine.rules.health_score import compute_health_score

# category, the metric it counts, the metric that says how much there is to count in
SCALED = [
    ("design", "error_count", "total_methods"),
    ("duplication", "clone_group_count", "total_methods"),
    ("dead_code", "dead_function_count", "total_methods"),
    ("naming", "naming_violations", "total_methods"),
    ("dependencies", "dependency_issues", "total_dependencies"),
]
SMALL = {"total_methods": 100, "total_dependencies": 10}


def _score(category: str, metrics: dict[str, int]) -> float:
    return next(c.score for c in compute_health_score(metrics).categories if c.category == category)


@pytest.mark.parametrize(("category", "count", "size"), SCALED)
def test_ten_times_the_code_with_ten_times_the_findings_scores_the_same(category, count, size):
    small = _score(category, {count: 3, size: SMALL[size]})
    large = _score(category, {count: 30, size: SMALL[size] * 10})

    assert small == large < 100


@pytest.mark.parametrize(("category", "count", "size"), SCALED)
def test_a_tiny_project_is_not_punished_for_being_tiny(category, count, size):
    assert _score(category, {count: 1, size: 2}) == _score(category, {count: 1, size: SMALL[size]})


def test_one_security_finding_costs_the_same_in_any_project():
    small = _score("security", {"security_findings": 1, "total_methods": 100})

    assert small == _score("security", {"security_findings": 1, "total_methods": 100_000}) == 85
