"""
Health rules: complexity.

Rules: see __all__
"""

from __future__ import annotations

from itertools import combinations

from eidos.engine.graph.graph_builder import CodeGraph
from eidos.engine.graph.models import SymbolInfo, SymbolKind
from eidos.engine.rules.code_health import HealthConfig, RuleCategory, Severity, SymbolRule

__all__ = [
    "HighFanOutRule",
    "HighFanInRule",
    "TooManyChildrenRule",
    "CouplingBetweenObjectsRule",
    "LackOfCohesionRule",
    "ComplexityDensityRule",
    "HighCyclomaticRule",
    "VeryHighCyclomaticRule",
    "HighCognitiveRule",
    "VeryHighCognitiveRule",
    "ComplexityPerLineRule",
]

_METHODS = (SymbolKind.METHOD, SymbolKind.CONSTRUCTOR)
_CLASSES = (SymbolKind.CLASS, SymbolKind.STRUCT)


def _lines(symbol: SymbolInfo) -> int:
    return symbol.end_line - symbol.start_line + 1


class _ComplexityRule(SymbolRule):
    category = RuleCategory.COMPLEXITY
    severity = Severity.WARNING


class HighFanOutRule(_ComplexityRule):
    rule_id = "CX001"
    rule_name = "high_fan_out"
    description = "Method calls too many other methods"
    kinds = _METHODS
    suggestion = "Extract logic into intermediate methods"

    def verdict(self, symbol: SymbolInfo, graph: CodeGraph, config: HealthConfig) -> str | None:
        fan_out = graph.fan_out(symbol.fq_name)
        if fan_out <= config.max_fan_out:
            return None
        return f"Fan-out is {fan_out} (max {config.max_fan_out})"


class HighFanInRule(_ComplexityRule):
    rule_id = "CX002"
    rule_name = "high_fan_in"
    severity = Severity.INFO
    description = "Symbol is called by too many others (change is risky)"
    suggestion = "High fan-in = high risk. Ensure thorough test coverage"

    def verdict(self, symbol: SymbolInfo, graph: CodeGraph, config: HealthConfig) -> str | None:
        fan_in = graph.fan_in(symbol.fq_name)
        if fan_in <= config.max_fan_in:
            return None
        return f"Fan-in is {fan_in} (max {config.max_fan_in})"


class TooManyChildrenRule(_ComplexityRule):
    rule_id = "CX003"
    rule_name = "too_many_members"
    description = "Class has too many direct members"
    kinds = _CLASSES
    suggestion = "Split into smaller, focused classes"

    def verdict(self, symbol: SymbolInfo, graph: CodeGraph, config: HealthConfig) -> str | None:
        count = len(graph.get_children(symbol.fq_name))
        if count <= config.max_children:
            return None
        return f"Class has {count} members (max {config.max_children})"


def _classes_used(symbol: SymbolInfo, graph: CodeGraph) -> set[str]:
    """The other classes whose members the methods of this class call."""
    callees = (c for child in graph.get_children(symbol.fq_name) for c in graph.get_callees(child))
    parents = {graph.symbols[c].parent_fq_name for c in callees if c in graph.symbols}
    return {p for p in parents if p and p != symbol.fq_name}


class CouplingBetweenObjectsRule(_ComplexityRule):
    rule_id = "MT001"
    rule_name = "high_coupling"
    description = "Class depends on too many other classes (CBO metric)"
    kinds = _CLASSES
    suggestion = "Reduce dependencies; apply dependency inversion"

    def verdict(self, symbol: SymbolInfo, graph: CodeGraph, config: HealthConfig) -> str | None:
        threshold = config.max_fan_out  # reuse
        count = len(_classes_used(symbol, graph))
        if count <= threshold:
            return None
        return f"Coupled to {count} classes (CBO > {threshold})"


class LackOfCohesionRule(_ComplexityRule):
    rule_id = "MT002"
    rule_name = "low_cohesion"
    description = "Class methods operate on disjoint sets of dependencies (LCOM-like)"
    kinds = _CLASSES
    suggestion = "Split into focused classes with shared state"

    def verdict(self, symbol: SymbolInfo, graph: CodeGraph, config: HealthConfig) -> str | None:
        calls = [
            set(graph.get_callees(c))
            for c in graph.get_children(symbol.fq_name)
            if c in graph.symbols and graph.symbols[c].kind == SymbolKind.METHOD
        ]
        if len(calls) < 4:
            return None
        pairs = list(combinations(calls, 2))
        cohesion = sum(1 for a, b in pairs if a & b) / len(pairs)
        if cohesion >= 0.2:
            return None
        return f"Low cohesion ({cohesion:.0%}) -- methods share few dependencies"


class ComplexityDensityRule(_ComplexityRule):
    rule_id = "MT003"
    rule_name = "complexity_density"
    description = "Method has high fan-out relative to its size (too much in too few lines)"
    kinds = (SymbolKind.METHOD,)
    suggestion = "Extract helper methods to reduce density"

    def verdict(self, symbol: SymbolInfo, graph: CodeGraph, config: HealthConfig) -> str | None:
        lines = _lines(symbol)
        fan_out = graph.fan_out(symbol.fq_name)
        big_enough = lines >= 5 and fan_out >= 5
        if not big_enough or fan_out / lines <= 0.5:
            return None
        return f"Complexity density {fan_out / lines:.2f} ({fan_out} calls in {lines} lines)"


class _OverLimit(_ComplexityRule):
    """A measurement of a function that must stay under a limit."""

    kinds = _METHODS
    measure: str  # the field of the symbol
    setting: str  # the config value that overrides the limit
    limit: int
    label: str

    def verdict(self, symbol: SymbolInfo, graph: CodeGraph, config: HealthConfig) -> str | None:
        threshold = getattr(config, self.setting, self.limit)
        value = getattr(symbol, self.measure)
        if value <= threshold:
            return None
        return f"{self.label} is {value} (max {threshold})"


class HighCyclomaticRule(_OverLimit):
    rule_id = "CX004"
    rule_name = "high_cyclomatic_complexity"
    description = "Cyclomatic complexity exceeds 15"
    measure, setting, limit = "cyclomatic_complexity", "max_cyclomatic", 15
    label = "Cyclomatic complexity"
    suggestion = "Split into smaller functions with fewer branches"


class VeryHighCyclomaticRule(_OverLimit):
    rule_id = "CX005"
    rule_name = "very_high_cyclomatic_complexity"
    severity = Severity.ERROR
    description = "Cyclomatic complexity exceeds 30"
    measure, setting, limit = "cyclomatic_complexity", "max_cyclomatic_error", 30
    label = "Cyclomatic complexity"
    suggestion = "This function is extremely complex; refactor urgently"


class HighCognitiveRule(_OverLimit):
    rule_id = "CX006"
    rule_name = "high_cognitive_complexity"
    description = "Cognitive complexity exceeds 20"
    measure, setting, limit = "cognitive_complexity", "max_cognitive", 20
    label = "Cognitive complexity"
    suggestion = "Reduce nesting depth; extract nested logic into helpers"


class VeryHighCognitiveRule(_OverLimit):
    rule_id = "CX007"
    rule_name = "very_high_cognitive_complexity"
    severity = Severity.ERROR
    description = "Cognitive complexity exceeds 40"
    measure, setting, limit = "cognitive_complexity", "max_cognitive_error", 40
    label = "Cognitive complexity"
    suggestion = "This function is extremely hard to understand; refactor urgently"


class ComplexityPerLineRule(_ComplexityRule):
    rule_id = "CX008"
    rule_name = "complexity_per_line"
    description = "Cyclomatic complexity per line of code is too high"
    kinds = _METHODS
    suggestion = "Nearly every line is a branch; simplify the logic"

    def verdict(self, symbol: SymbolInfo, graph: CodeGraph, config: HealthConfig) -> str | None:
        branches, lines = symbol.cyclomatic_complexity, _lines(symbol)
        big_enough = min(lines, branches) >= 3
        if not big_enough or branches / lines <= 0.5:
            return None
        return f"CC/LOC ratio is {branches / lines:.2f} ({branches} branches in {lines} lines)"
