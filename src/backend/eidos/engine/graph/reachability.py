"""What a set of symbols leads to, through calls, uses, members and replaced methods."""

from __future__ import annotations

from collections import defaultdict, deque

from eidos.engine.graph.graph_builder import CodeGraph
from eidos.engine.graph.models import EdgeType, SymbolKind


def reachable_from(roots: set[str], graph: CodeGraph) -> set[str]:
    """Everything the roots lead to. An import alone does not count as use."""
    forward = _overrides(graph)
    for edge in graph.edges:
        if edge.edge_type != EdgeType.IMPORTS and edge.target_fq_name in graph.symbols:
            forward[edge.source_fq_name].add(edge.target_fq_name)
    return _reached(roots, forward)


def _reached(roots: set[str], forward: dict[str, set[str]]) -> set[str]:
    visited = set(roots)
    queue = deque(roots)
    while queue:
        found = forward.get(queue.popleft(), set()) - visited
        visited |= found
        queue.extend(found)
    return visited


def _overrides(graph: CodeGraph) -> defaultdict[str, set[str]]:
    """Method -> the methods that replace it in subclasses: a call may land on any of them."""
    subclasses: defaultdict[str, set[str]] = defaultdict(set)
    for edge in graph.edges:
        if edge.edge_type in (EdgeType.INHERITS, EdgeType.IMPLEMENTS):
            subclasses[edge.target_fq_name].add(edge.source_fq_name)

    methods: defaultdict[str, dict[str, str]] = defaultdict(dict)
    for symbol in graph.symbols.values():
        if symbol.kind == SymbolKind.METHOD and symbol.parent_fq_name:
            methods[symbol.parent_fq_name][symbol.name] = symbol.fq_name

    overrides: defaultdict[str, set[str]] = defaultdict(set)
    for base in list(subclasses):
        for subclass in _reached({base}, subclasses) - {base}:
            for name in methods[base].keys() & methods[subclass].keys():
                overrides[methods[base][name]].add(methods[subclass][name])
    return overrides
