"""
Health rules: design.

Rules: see __all__
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterator

from eidos.engine.graph.graph_builder import CodeGraph
from eidos.engine.graph.models import EdgeType, SymbolInfo, SymbolKind
from eidos.engine.rules.code_health import (
    HealthConfig,
    HealthFinding,
    HealthRule,
    RuleCategory,
    Severity,
    SymbolRule,
)

__all__ = [
    "CircularDependencyRule",
    "OrphanClassRule",
    "DeadMethodRule",
    "FeatureEnvyRule",
    "DataClassSmellRule",
    "ShotgunSurgeryRule",
    "MiddleManRule",
    "SpeculativeGeneralityRule",
    "LazyClassRule",
    "ModuleTangleRule",
]

_CLASSES = (SymbolKind.CLASS, SymbolKind.STRUCT)
_BEHAVIOUR = (SymbolKind.METHOD, SymbolKind.CONSTRUCTOR)
_ENTRY_NAMES = {"main", "run", "start", "execute", "handle", "Main"}


def _parent_class(fq_name: str, graph: CodeGraph) -> str:
    """Get the parent class/struct FQ name for a symbol."""
    symbol = graph.symbols.get(fq_name)
    if symbol and symbol.parent_fq_name:
        return symbol.parent_fq_name
    parts = fq_name.rsplit(".", 1)
    return parts[0] if len(parts) > 1 else ""


def _members(symbol: SymbolInfo, graph: CodeGraph, *kinds: SymbolKind) -> list[str]:
    """The direct members of these kinds."""
    return [
        c
        for c in graph.get_children(symbol.fq_name)
        if c in graph.symbols and graph.symbols[c].kind in kinds
    ]


def _parents_of(names: list[str], graph: CodeGraph) -> list[str]:
    """The class of each of these symbols that has one."""
    parents = (graph.symbols[n].parent_fq_name for n in names if n in graph.symbols)
    return [p for p in parents if p]


def _dependencies(
    graph: CodeGraph, kinds: tuple[EdgeType, ...], owner: Callable[[str], str]
) -> dict[str, set[str]]:
    """Who depends on whom, over these relationships. `owner`: what a symbol is part of."""
    uses: dict[str, set[str]] = {}
    for edge in graph.edges:
        if edge.edge_type not in kinds:
            continue
        source, target = owner(edge.source_fq_name), owner(edge.target_fq_name)
        if "" not in (source, target) and source != target:
            uses.setdefault(source, set()).add(target)
    return uses


def _mutual(dependencies: dict[str, set[str]]) -> Iterator[tuple[str, str]]:
    """Each two that depend on each other, once."""
    both = (
        (source, target)
        for source, targets in dependencies.items()
        for target in targets
        if source in dependencies.get(target, set())
    )
    seen: set[frozenset[str]] = set()
    for source, target in both:
        if frozenset((source, target)) not in seen:
            seen.add(frozenset((source, target)))
            yield source, target


class CircularDependencyRule(HealthRule):
    rule_id = "DS001"
    rule_name = "circular_dependency"
    category = RuleCategory.DESIGN
    severity = Severity.WARNING
    description = "Modules/classes have circular dependencies"

    def check(self, graph: CodeGraph, config: HealthConfig) -> list[HealthFinding]:
        calls = _dependencies(
            graph, (EdgeType.CALLS, EdgeType.USES), lambda name: _parent_class(name, graph)
        )
        return [
            self.finding(
                graph.symbols.get(source),
                f"Circular dependency: {source} <-> {target}",
                "Break the cycle with an interface or mediator",
                fq_name=source,
            )
            for source, target in _mutual(calls)
        ]


class OrphanClassRule(HealthRule):
    rule_id = "DS002"
    rule_name = "orphan_class"
    category = RuleCategory.DESIGN
    severity = Severity.INFO
    description = "Class is never referenced by any other symbol"

    def check(self, graph: CodeGraph, config: HealthConfig) -> list[HealthFinding]:
        referenced = {edge.target_fq_name for edge in graph.edges}
        return [
            self.finding(
                symbol,
                "Class is never referenced (possibly dead code)",
                "Remove if unused, or verify it is an entry point",
            )
            for symbol in graph.symbols.values()
            if symbol.kind in _CLASSES
            and referenced.isdisjoint([symbol.fq_name, *graph.get_children(symbol.fq_name)])
        ]


class _DesignRule(SymbolRule):
    category = RuleCategory.DESIGN
    severity = Severity.INFO


class DeadMethodRule(_DesignRule):
    rule_id = "SM001"
    rule_name = "dead_method"
    severity = Severity.WARNING
    description = "Method is never called (zero fan-in, not a constructor or entry point)"
    kinds = (SymbolKind.METHOD,)
    suggestion = "Remove if unused, or add tests that exercise it"

    def verdict(self, symbol: SymbolInfo, graph: CodeGraph, config: HealthConfig) -> str | None:
        if symbol.name in _ENTRY_NAMES or symbol.name.startswith("test"):
            return None
        return "Method is never called (dead code)" if graph.fan_in(symbol.fq_name) == 0 else None


class FeatureEnvyRule(_DesignRule):
    rule_id = "SM002"
    rule_name = "feature_envy"
    severity = Severity.WARNING
    description = "Method calls more methods from another class than from its own"
    kinds = (SymbolKind.METHOD,)
    suggestion = "Move this method to the class it envies"

    def verdict(self, symbol: SymbolInfo, graph: CodeGraph, config: HealthConfig) -> str | None:
        callees = graph.get_callees(symbol.fq_name)
        if not symbol.parent_fq_name or len(callees) < 3:
            return None
        counts = Counter(_parents_of(callees, graph))
        own = counts.pop(symbol.parent_fq_name, 0)
        envied = next((c for c in counts.items() if c[1] > own and c[1] >= 3), None)
        if envied is None:
            return None
        return f"Method calls {envied[1]} methods on {envied[0]} but only {own} on its own class"


class DataClassSmellRule(_DesignRule):
    rule_id = "SM003"
    rule_name = "data_class"
    description = "Class is mostly fields with no behavior (anemic domain model)"
    kinds = _CLASSES
    suggestion = "Add behavior methods or use a plain DTO/record type"

    def verdict(self, symbol: SymbolInfo, graph: CodeGraph, config: HealthConfig) -> str | None:
        if len(graph.get_children(symbol.fq_name)) < 3:
            return None
        fields = len(_members(symbol, graph, SymbolKind.FIELD))
        methods = len(_members(symbol, graph, *_BEHAVIOUR))
        if fields < 4 or fields / (fields + methods) < 0.8:
            return None
        return f"Class has {fields} fields but only {methods} methods (anemic)"


class ShotgunSurgeryRule(_DesignRule):
    rule_id = "SM004"
    rule_name = "shotgun_surgery"
    severity = Severity.WARNING
    description = "Symbol is called from many different classes (changes ripple widely)"
    kinds = (SymbolKind.METHOD,)
    suggestion = "Reduce coupling; introduce an abstraction layer"

    def verdict(self, symbol: SymbolInfo, graph: CodeGraph, config: HealthConfig) -> str | None:
        callers = graph.get_callers(symbol.fq_name)
        classes = set(_parents_of(callers, graph))
        if len(callers) < 5 or len(classes) < 5:
            return None
        return f"Called from {len(classes)} different classes -- changes here cause shotgun surgery"


class MiddleManRule(_DesignRule):
    rule_id = "SM005"
    rule_name = "middle_man"
    description = "Class delegates everything (all methods just call one other class)"
    kinds = _CLASSES
    suggestion = "Remove the middle man; let callers use the target directly"

    def verdict(self, symbol: SymbolInfo, graph: CodeGraph, config: HealthConfig) -> str | None:
        calls = [graph.get_callees(m) for m in _members(symbol, graph, SymbolKind.METHOD)]
        if len(calls) < 3 or any(len(callees) != 1 for callees in calls):
            return None
        targets = set(_parents_of([callees[0] for callees in calls], graph))
        if len(targets) != 1:
            return None
        return f"All methods delegate to {targets.pop()} (middle man)"


class SpeculativeGeneralityRule(HealthRule):
    rule_id = "SM006"
    rule_name = "speculative_generality"
    category = RuleCategory.DESIGN
    severity = Severity.INFO
    description = "Interface has zero or one implementor"

    def check(self, graph: CodeGraph, config: HealthConfig) -> list[HealthFinding]:
        implementors = Counter(
            e.target_fq_name for e in graph.edges if e.edge_type == EdgeType.IMPLEMENTS
        )
        return [
            self.finding(
                symbol,
                f"Interface has {implementors[symbol.fq_name]} implementor(s) "
                "-- may be speculative generality",
                "Remove if premature; add when a second implementation exists",
            )
            for symbol in graph.symbols.values()
            if symbol.kind == SymbolKind.INTERFACE and implementors[symbol.fq_name] <= 1
        ]


class LazyClassRule(_DesignRule):
    rule_id = "SM007"
    rule_name = "lazy_class"
    description = "Class has only one method (too little behavior to justify a class)"
    kinds = _CLASSES
    suggestion = "Merge into caller or promote to a function"

    def verdict(self, symbol: SymbolInfo, graph: CodeGraph, config: HealthConfig) -> str | None:
        methods = _members(symbol, graph, *_BEHAVIOUR)
        if len(methods) != 1 or len(graph.get_children(symbol.fq_name)) > 2:
            return None
        return "Class has only 1 method (lazy class)"


class ModuleTangleRule(HealthRule):
    rule_id = "AR001"
    rule_name = "module_tangle"
    category = RuleCategory.DESIGN
    severity = Severity.WARNING
    description = "Namespace has circular dependencies with other namespaces"

    def check(self, graph: CodeGraph, config: HealthConfig) -> list[HealthFinding]:
        namespaces = {name: symbol.namespace for name, symbol in graph.symbols.items()}
        uses = _dependencies(
            graph,
            (EdgeType.CALLS, EdgeType.USES, EdgeType.IMPORTS),
            lambda name: namespaces.get(name, ""),
        )
        return [
            self.finding(
                None,
                f"Module tangle: {source} <-> {target}",
                "Break cycle with dependency inversion or facade",
                fq_name=source,
            )
            for source, target in _mutual(uses)
        ]
