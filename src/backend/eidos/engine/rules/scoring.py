"""The one health score: what a graph measures, weighed by `health_score`."""

from __future__ import annotations

from collections import Counter
from typing import Any

from eidos.engine.graph.clone_detection import detect_clones
from eidos.engine.graph.graph_builder import CodeGraph
from eidos.engine.graph.models import SymbolKind
from eidos.engine.graph.outside_callers import is_test_file
from eidos.engine.rules.code_health import HealthFinding, RuleCategory
from eidos.engine.rules.health_rules.clones import clone_candidates
from eidos.engine.rules.health_score import HealthScore, compute_health_score

LONG_FUNCTION_LINES = 30
_FUNCTIONS = (SymbolKind.METHOD, SymbolKind.CONSTRUCTOR)


def _size_and_complexity(graph: CodeGraph) -> dict[str, Any]:
    functions = [s for s in graph.symbols.values() if s.kind in _FUNCTIONS]
    values = [s.cyclomatic_complexity for s in functions]
    return {
        "total_methods": len(functions),
        "avg_cyclomatic_complexity": round(sum(values) / len(values), 2) if values else 0.0,
        "max_cyclomatic_complexity": max(values, default=0),
        "long_function_count": sum(
            1 for s in functions if s.end_line - s.start_line > LONG_FUNCTION_LINES
        ),
        "total_public_count": max(
            sum(1 for s in graph.symbols.values() if s.kind != SymbolKind.FIELD), 1
        ),
        "has_tests": any(is_test_file(s.file_path) for s in graph.symbols.values()),
    }


def graph_metrics(graph: CodeGraph, findings: list[HealthFinding]) -> dict[str, Any]:
    """The numbers behind scores and quality gates. `findings`: those of every rule."""
    by_rule = Counter(f.rule_id for f in findings)
    by_severity = Counter(str(f.severity) for f in findings)
    by_category = Counter(f.category for f in findings)
    clones = detect_clones(clone_candidates(graph))
    return {
        **_size_and_complexity(graph),
        "total_findings": len(findings),
        "error_count": by_severity["critical"] + by_severity["error"],
        "warning_count": by_severity["warning"],
        "findings_by_rule": dict(by_rule),
        "total_dependencies": len(graph.dependencies),
        "clone_group_count": len(clones.exact_clone_groups) + len(clones.near_clone_pairs),
        "dead_function_count": by_rule["DC001"],
        "undocumented_public_count": by_rule["DOC001"],
        "naming_violations": by_category[RuleCategory.NAMING],
        "security_findings": by_category[RuleCategory.SECURITY],
        "dependency_issues": sum(n for rule, n in by_rule.items() if rule.startswith("DEP")),
        "module_cycle_count": by_rule["MC005"],
        "instability_violation_count": by_rule["MC001"],
    }


def score_graph(
    graph: CodeGraph, findings: list[HealthFinding], coverage_percent: float = 0.0
) -> HealthScore:
    metrics = graph_metrics(graph, findings)
    return compute_health_score({**metrics, "coverage_percent": coverage_percent})
