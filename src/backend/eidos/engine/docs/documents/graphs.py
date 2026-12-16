"""Mermaid diagrams inside documents."""

from __future__ import annotations

from typing import Any

from eidos.engine.docs.models import DocSection

_FLOW_DEPTH = 3


def _mermaid_id(value: str) -> str:
    safe = "".join(ch if ch.isalnum() else "_" for ch in value)
    return "n_" + safe[:80]


def _node(name: str, label: str) -> str:
    safe = label.replace('"', "'").replace("\n", " ")
    return f'{_mermaid_id(name)}["{safe}"]'


def _short_name(value: str) -> str:
    return value.rsplit(".", 1)[-1] if value else value


def _fenced(direction: str, lines: list[str]) -> str:
    return "\n".join(["```mermaid", f"flowchart {direction}", *lines, "```"])


def _links(module: dict[str, Any], known: list[str]) -> list[str]:
    source = _mermaid_id(module.get("name", ""))
    return [
        f"    {source} --> {_mermaid_id(dep)}"
        for dep in module.get("dependencies", [])[:8]
        if dep in known
    ]


def module_graph(modules: list[dict[str, Any]]) -> DocSection:
    """Which module depends on which."""
    names = [m.get("name", "") for m in modules if m.get("name")]
    lines = [f"    {_node(name, name)}" for name in names[:40]]
    for module in modules[:40]:
        lines += _links(module, names)
    body = _fenced("LR", lines) if names else "No module graph available."
    return DocSection(heading="Interactive Module Graph", body=body)


def module_local_graph(module_name: str, dependencies: list[str]) -> DocSection:
    """What one module depends on."""
    heading = "Module Dependency Graph"
    if not dependencies:
        return DocSection(heading=heading, body="No module dependencies detected.")
    source = _mermaid_id(module_name)
    lines = [f"    {_node(module_name, module_name)}"]
    lines += [f"    {source} --> {_node(dep, dep)}" for dep in sorted(dependencies)[:20]]
    return DocSection(heading=heading, body=_fenced("LR", lines))


def _calls_between(entry: str, callees: dict[str, list[str]]) -> list[tuple[str, str]]:
    """The calls reached from `entry`, level by level, a few from each function."""
    calls: list[tuple[str, str]] = []
    seen = {entry}
    frontier = [entry]
    for _ in range(_FLOW_DEPTH):
        level = [(src, dst) for src in frontier[:12] for dst in callees.get(src, [])[:6]]
        calls += level
        frontier = list(dict.fromkeys(dst for _, dst in level if dst not in seen))
        seen.update(frontier)
    return calls


def flow_graph(entry: str, callees: dict[str, list[str]]) -> DocSection:
    """The call graph of a flow."""
    lines = [
        f"    {_node(src, _short_name(src))} --> {_node(dst, _short_name(dst))}"
        for src, dst in _calls_between(entry, callees)
    ]
    body = _fenced("TD", lines) if lines else "No call graph available."
    return DocSection(heading="Call Flow Graph", body=body)
