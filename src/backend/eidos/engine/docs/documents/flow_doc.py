"""The call chain that starts at one entry point."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from eidos.engine.docs.documents.common import cite, find_summary, listed
from eidos.engine.docs.documents.graphs import flow_graph
from eidos.engine.docs.models import DocSection, DocType, GeneratedDocument
from eidos.engine.docs.templates import (
    SEC_CALLERS,
    SEC_FLOW_STEPS,
    SEC_OVERVIEW,
    SEC_SIDE_EFFECTS,
    get_template_sections,
)

_MAX_STEPS = 30
_SIDE_EFFECT_WORDS = ("write", "save", "delete", "send", "post", "log", "emit")


@dataclass(frozen=True)
class Flow:
    entry: str
    symbols: dict[str, dict[str, Any]]
    edges: list[dict[str, Any]]
    summaries: list[dict[str, Any]]
    steps: list[tuple[int, str]]


def _callees(edges: list[dict[str, Any]]) -> dict[str, list[str]]:
    callees: dict[str, list[str]] = defaultdict(list)
    for e in edges:
        if e.get("edge_type") == "calls":
            callees[e["source_fq_name"]].append(e["target_fq_name"])
    return callees


def _trace(entry: str, callees: dict[str, list[str]]) -> list[tuple[int, str]]:
    """Breadth first from the entry point: (depth, function)."""
    steps: list[tuple[int, str]] = []
    visited: set[str] = set()
    queue = [(0, entry)]
    while queue and len(steps) < _MAX_STEPS:
        depth, name = queue.pop(0)
        if name in visited:
            continue
        visited.add(name)
        steps.append((depth, name))
        queue += [(depth + 1, c) for c in callees.get(name, []) if c not in visited]
    return steps


def _overview(flow: Flow, heading: str) -> DocSection:
    summary = find_summary(flow.summaries, "symbol", flow.entry)
    return DocSection(heading=heading, body=summary or f"Call flow starting from `{flow.entry}`.")


def _step_line(flow: Flow, depth: int, name: str) -> str:
    symbol = flow.symbols.get(name, {})
    indent = "  " * depth
    return f"{indent}- `{name}` ({symbol.get('kind', '?')}) [{symbol.get('file_path', '')}]"


def _steps(flow: Flow, heading: str) -> DocSection:
    lines = [_step_line(flow, depth, name) for depth, name in flow.steps]
    reached = [(name, flow.symbols.get(name, {})) for _, name in flow.steps]
    citations = [cite(s, to_end=True) for _, s in reached if s.get("file_path")]
    return listed(heading, lines, "No steps traced.", citations)


def _callers(flow: Flow, heading: str) -> DocSection:
    callers = {name for name, targets in _callees(flow.edges).items() if flow.entry in targets}
    return listed(heading, [f"- `{c}`" for c in sorted(callers)], "No callers found.")


def _side_effects(flow: Flow, heading: str) -> DocSection:
    lines = [
        f"- `{name}` may perform I/O or mutations."
        for _, name in flow.steps
        if any(word in name.lower() for word in _SIDE_EFFECT_WORDS)
    ]
    return listed(heading, lines, "No obvious side effects.")


_BUILDERS: dict[str, Callable[[Flow, str], DocSection]] = {
    SEC_OVERVIEW: _overview,
    SEC_FLOW_STEPS: _steps,
    SEC_CALLERS: _callers,
    SEC_SIDE_EFFECTS: _side_effects,
}


def generate_flow_doc(
    snapshot_id: str,
    entry_fq_name: str,
    symbols: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    summaries: list[dict[str, Any]],
) -> GeneratedDocument:
    """Generate a flow document tracing a call chain from an entry point."""
    doc = GeneratedDocument(
        doc_type=DocType.FLOW,
        title=f"Flow: {entry_fq_name}",
        snapshot_id=snapshot_id,
        scope_id=entry_fq_name,
    )
    callees = _callees(edges)
    doc.sections.append(flow_graph(entry_fq_name, callees))
    by_name = {s["fq_name"]: s for s in symbols if "fq_name" in s}
    flow = Flow(entry_fq_name, by_name, edges, summaries, _trace(entry_fq_name, callees))
    for key, heading in get_template_sections(DocType.FLOW):
        builder = _BUILDERS.get(key)
        doc.sections.append(builder(flow, heading) if builder else DocSection(heading=heading))
    return doc
