"""
Mermaid diagram generators for documentation.

Converts code graph data (symbols, edges, modules) into Mermaid diagram syntax
that can be embedded directly in Markdown documentation.
"""

from __future__ import annotations

import enum
import sys
from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from itertools import islice
from typing import Any


class DiagramType(enum.StrEnum):
    """Supported Mermaid diagram types."""

    CLASS_DIAGRAM = "classDiagram"
    SEQUENCE = "sequenceDiagram"
    FLOWCHART = "flowchart"
    DEPENDENCY_GRAPH = "graph"
    ER_DIAGRAM = "erDiagram"


@dataclass
class DiagramConfig:
    """Configuration for diagram generation."""

    max_nodes: int = 25
    max_edges: int = 50
    collapse_threshold: int = 3  # modules with < N symbols get collapsed
    direction: str = "TD"  # TD (top-down), LR (left-right)
    show_edge_labels: bool = False


@dataclass
class MermaidDiagram:
    """A generated Mermaid diagram."""

    diagram_type: DiagramType
    title: str
    content: str
    node_count: int = 0
    edge_count: int = 0

    def to_markdown(self) -> str:
        """Render as a Markdown code block."""
        return f"```mermaid\n{self.content}\n```"


# ---------------------------------------------------------------------------
# Dependency Graph (module-level)
# ---------------------------------------------------------------------------


def _module_dependencies(
    symbols: list[dict[str, Any]], edges: list[dict[str, Any]]
) -> dict[str, set[str]]:
    namespace_of = {s.get("fq_name", ""): s.get("namespace", "") for s in symbols}
    dependencies: dict[str, set[str]] = {}
    for e in edges:
        source = namespace_of.get(e.get("source_fq_name", ""), "")
        target = namespace_of.get(e.get("target_fq_name", ""), "")
        if "" not in (source, target) and source != target:
            dependencies.setdefault(source, set()).add(target)
    return dependencies


def _most_connected(dependencies: dict[str, set[str]], names: set[str], limit: int) -> set[str]:
    connectivity: Counter[str] = Counter()
    for source, targets in dependencies.items():
        if source in names:
            connectivity[source] += len(targets)
        connectivity.update(t for t in targets if t in names)
    return {name for name, _ in connectivity.most_common(limit)}


def _shown_modules(
    dependencies: dict[str, set[str]], sizes: dict[str, int], cfg: DiagramConfig
) -> set[str]:
    """The modules that fit in one picture: the larger ones first, then the best connected."""
    names = set(dependencies).union(*dependencies.values())
    if len(names) <= cfg.max_nodes:
        return names
    significant = {n for n in names if sizes.get(n, 0) >= cfg.collapse_threshold}
    if len(significant) >= 3:
        names = significant
    if len(names) <= cfg.max_nodes:
        return names
    return _most_connected(dependencies, names, cfg.max_nodes)


def _module_node(node_id: str, name: str, size: int) -> str:
    label = f"{_short_name(name)} ({size})" if size else _short_name(name)
    return f'    {node_id}["{label}"]'


def generate_dependency_graph(
    modules: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    symbols: list[dict[str, Any]],
    config: DiagramConfig | None = None,
) -> MermaidDiagram:
    """Generate a module dependency graph (flowchart)."""
    cfg = config or DiagramConfig()
    dependencies = _module_dependencies(symbols, edges)
    sizes = {m.get("name", ""): m.get("symbol_count", 0) for m in modules}
    names = sorted(_shown_modules(dependencies, sizes, cfg))
    ids = {name: f"N{i}" for i, name in enumerate(names)}
    links = [
        f"    {ids[source]} --> {ids[target]}"
        for source, targets in dependencies.items()
        for target in targets
        if source in ids and target in ids
    ][: cfg.max_edges]
    nodes = [_module_node(ids[name], name, sizes.get(name, 0)) for name in names]
    return MermaidDiagram(
        diagram_type=DiagramType.DEPENDENCY_GRAPH,
        title="Module Dependencies",
        content="\n".join([f"graph {cfg.direction}", *nodes, *links]),
        node_count=len(ids),
        edge_count=len(links),
    )


# ---------------------------------------------------------------------------
# Class Diagram (for a module)
# ---------------------------------------------------------------------------

_TYPE_KINDS = {"class", "interface", "struct", "record", "enum"}


_STEREOTYPES = {"interface": "<<interface>>", "enum": "<<enumeration>>"}
_ARROWS = {"inherits": "<|--", "implements": "<|.."}


def _method_of_class(method: dict[str, Any]) -> str:
    visibility = "+" if "public" in method.get("modifiers", "") else "-"
    return f"        {visibility}{method.get('name', '')}()"


def _class_block(symbol: dict[str, Any], methods: list[dict[str, Any]]) -> list[str]:
    fq_name = symbol.get("fq_name", "")
    stereotype = _STEREOTYPES.get(symbol.get("kind", "class"))
    own = [m for m in methods if m.get("fq_name", "").startswith(fq_name + ".")]
    return [
        f"    class {_safe_class_name(symbol.get('name', fq_name))} {{",
        *([f"        {stereotype}"] if stereotype else []),
        *(_method_of_class(m) for m in own[:8]),  # limit methods per class
        "    }",
    ]


def _relationships_between(
    names: set[str], edges: list[dict[str, Any]], max_edges: int
) -> list[str]:
    """Inheritance and implementation always; calls while there is room."""
    lines: list[str] = []
    for e in edges:
        kind = e.get("edge_type", "")
        source, target = e.get("source_fq_name", ""), e.get("target_fq_name", "")
        if source not in names or target not in names:
            continue
        source_name = _safe_class_name(_last_part(source))
        target_name = _safe_class_name(_last_part(target))
        if kind in _ARROWS:
            lines.append(f"    {target_name} {_ARROWS[kind]} {source_name}")
        elif kind == "calls" and len(lines) < max_edges:
            lines.append(f"    {source_name} --> {target_name}")
    return lines


def generate_class_diagram(
    module_name: str,
    symbols: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    config: DiagramConfig | None = None,
) -> MermaidDiagram:
    """Generate a class diagram for a single module."""
    cfg = config or DiagramConfig()
    members = [s for s in symbols if s.get("namespace") == module_name]
    types = [s for s in members if s.get("kind") in _TYPE_KINDS][: cfg.max_nodes]
    methods = [s for s in members if s.get("kind") in ("method", "function")]
    blocks = [line for t in types for line in _class_block(t, methods)]
    names = {t.get("fq_name", "") for t in types}
    links = _relationships_between(names, edges, cfg.max_edges)
    return MermaidDiagram(
        diagram_type=DiagramType.CLASS_DIAGRAM,
        title=f"Class Diagram: {module_name}",
        content="\n".join(["classDiagram", *blocks, *links]),
        node_count=len(types),
        edge_count=len(links),
    )


# ---------------------------------------------------------------------------
# Sequence Diagram (for a flow)
# ---------------------------------------------------------------------------


def _callees(edges: list[dict[str, Any]]) -> dict[str, list[str]]:
    callees: dict[str, list[str]] = defaultdict(list)
    for e in edges:
        if e.get("edge_type") == "calls":
            callees[e["source_fq_name"]].append(e["target_fq_name"])
    return callees


def _calls_from(
    entry: str, edges: list[dict[str, Any]], max_edges: int, max_followed: int
) -> list[tuple[str, str]]:
    """The calls reached from `entry`, breadth first. `max_followed`: functions looked into."""
    callees = _callees(edges)
    calls: list[tuple[str, str]] = []
    visited = {entry}
    queue = [entry]
    while queue and len(calls) < max_edges:
        current = queue.pop(0)
        for target in callees.get(current, [])[: max_edges - len(calls)]:
            calls.append((current, target))
            if target not in visited and len(visited) < max_followed:
                visited.add(target)
                queue.append(target)
    return calls


def _participants(
    calls: list[tuple[str, str]], symbols: list[dict[str, Any]]
) -> list[tuple[str, str, str]]:
    """(caller's module, called module, function called) for each call."""
    module_of = {
        s.get("fq_name", ""): s.get("namespace", "") or _last_part(s.get("fq_name", ""))
        for s in symbols
    }
    return [
        (
            module_of.get(source, _last_part(source)),
            module_of.get(target, _last_part(target)),
            _last_part(target),
        )
        for source, target in calls
    ]


def generate_sequence_diagram(
    entry_fq_name: str,
    symbols: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    config: DiagramConfig | None = None,
) -> MermaidDiagram:
    """Generate a sequence diagram for a call flow starting from entry point."""
    cfg = config or DiagramConfig()
    calls = _calls_from(entry_fq_name, edges, cfg.max_edges, sys.maxsize)
    messages = _participants(calls, symbols)
    shown = sorted({name for source, target, _ in messages for name in (source, target)})
    shown = shown[: cfg.max_nodes]
    arrows = [
        f"    {_safe_participant(source)}->>+{_safe_participant(target)}: {function}()"
        for source, target, function in messages
        # self-calls are left out for clarity
        if source != target and {source, target} <= set(shown)
    ]
    header = [f"    participant {_safe_participant(p)}" for p in shown]
    return MermaidDiagram(
        diagram_type=DiagramType.SEQUENCE,
        title=f"Sequence: {_last_part(entry_fq_name)}",
        content="\n".join(["sequenceDiagram", *header, *arrows]),
        node_count=len(shown),
        edge_count=len(arrows),
    )


# ---------------------------------------------------------------------------
# Flowchart (for a single function's call tree)
# ---------------------------------------------------------------------------


def generate_flowchart(
    entry_fq_name: str,
    edges: list[dict[str, Any]],
    config: DiagramConfig | None = None,
) -> MermaidDiagram:
    """Generate a flowchart showing call tree from an entry point."""
    cfg = config or DiagramConfig()
    calls = _calls_from(entry_fq_name, edges, cfg.max_edges, cfg.max_nodes)
    names = sorted({name for call in calls for name in call})
    ids = {name: f"F{i}" for i, name in enumerate(names)}
    # listed in the order of the identifiers as text, so F10 comes before F2
    nodes = [
        f'    {node_id}["{_last_part(name)}"]'
        for name, node_id in sorted(ids.items(), key=lambda x: x[1])
    ]
    links = [f"    {ids[source]} --> {ids[target]}" for source, target in calls]
    return MermaidDiagram(
        diagram_type=DiagramType.FLOWCHART,
        title=f"Call Flow: {_last_part(entry_fq_name)}",
        content="\n".join([f"flowchart {cfg.direction}", *nodes, *links]),
        node_count=len(ids),
        edge_count=len(links),
    )


# ---------------------------------------------------------------------------
# ER Diagram (from classes with relationships)
# ---------------------------------------------------------------------------


def _one_of_each_pair(
    names: set[str], edges: list[dict[str, Any]]
) -> Iterator[tuple[str, str, str]]:
    """(source, target, kind), once for any two of these types that are related."""
    seen: set[frozenset[str]] = set()
    for e in edges:
        source, target = e.get("source_fq_name", ""), e.get("target_fq_name", "")
        pair = frozenset((source, target))
        related = len(pair) == 2 and pair <= names
        if not related or pair in seen:
            continue
        seen.add(pair)
        yield source, target, e.get("edge_type", "calls")


def _er_relationship(source: str, target: str, kind: str) -> str:
    source_name = _safe_class_name(_last_part(source))
    target_name = _safe_class_name(_last_part(target))
    if kind in ("inherits", "implements"):
        return f"    {target_name} ||--o{{ {source_name} : {kind}"
    return f"    {source_name} }}o--o{{ {target_name} : uses"


def generate_er_diagram(
    symbols: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    config: DiagramConfig | None = None,
) -> MermaidDiagram:
    """Generate an ER diagram from class relationships."""
    cfg = config or DiagramConfig()
    types = [s for s in symbols if s.get("kind") in _TYPE_KINDS][: cfg.max_nodes]
    entities = [
        line
        for t in types
        for line in (
            f"    {_safe_class_name(t.get('name', ''))} {{",
            "        string name",
            "    }",
        )
    ]
    pairs = _one_of_each_pair({t.get("fq_name", "") for t in types}, edges)
    links = [_er_relationship(*found) for found in islice(pairs, cfg.max_edges)]
    return MermaidDiagram(
        diagram_type=DiagramType.ER_DIAGRAM,
        title="Entity Relationships",
        content="\n".join(["erDiagram", *entities, *links]),
        node_count=len(types),
        edge_count=len(links),
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _short_name(namespace: str) -> str:
    """Shorten a namespace for display."""
    parts = namespace.split(".")
    if len(parts) <= 2:
        return namespace
    return ".".join(parts[-2:])


def _last_part(fq_name: str) -> str:
    """Get the last part of a dotted name."""
    return fq_name.rsplit(".", 1)[-1] if "." in fq_name else fq_name


def _safe_class_name(name: str) -> str:
    """Make a name safe for Mermaid class diagrams."""
    return name.replace(" ", "_").replace("-", "_").replace("<", "").replace(">", "")


def _safe_participant(name: str) -> str:
    """Make a name safe for Mermaid sequence diagrams."""
    safe = name.replace(".", "_").replace(" ", "_").replace("-", "_")
    return safe.replace("<", "").replace(">", "")
