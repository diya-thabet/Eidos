"""The sections of the documents about a whole code base, one function for each."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from eidos.engine.docs.documents.common import listed
from eidos.engine.docs.models import Citation, DocSection
from eidos.engine.docs.templates import (
    SEC_CONFIGURATION,
    SEC_DEPENDENCIES,
    SEC_ENTRY_POINTS,
    SEC_HOTSPOTS,
    SEC_KEY_FLOWS,
    SEC_KNOWN_RISKS,
    SEC_METRICS,
    SEC_MODULES,
    SEC_OVERVIEW,
    SEC_QUICK_START,
    SEC_TECH_STACK,
)

_CONFIG_WORDS = ("config", "setting", "option", "startup")
_HTTP_KINDS = ("controller_action", "minimal_api")


@dataclass(frozen=True)
class Facts:
    """What is known about a code base."""

    symbols: list[dict[str, Any]]
    edges: list[dict[str, Any]]
    modules: list[dict[str, Any]]
    summaries: list[dict[str, Any]]
    entry_points: list[dict[str, Any]]
    metrics: list[dict[str, Any]]


def _overview(facts: Facts, heading: str) -> DocSection:
    kinds = Counter(s.get("kind", "unknown") for s in facts.symbols)
    parts = [f"{count} {kind}(s)" for kind, count in kinds.most_common()]
    body = (
        f"Codebase contains {len(facts.symbols)} symbols "
        f"({', '.join(parts)}), "
        f"{len(facts.edges)} relationships, "
        f"and {len(facts.modules)} modules."
    )
    return DocSection(heading=heading, body=body)


def _tech_stack(facts: Facts, heading: str) -> DocSection:
    languages = Counter(s.get("file_path", "").rsplit(".", 1)[-1] for s in facts.symbols)
    lines = [f"- **{ext}**: {count} symbols" for ext, count in languages.most_common(5)]
    return listed(heading, lines, "Unknown.")


def _module_line(module: dict[str, Any]) -> str:
    deps = module.get("dependencies", [])
    suffix = f" -> {', '.join(deps[:3])}" if deps else ""
    return (
        f"- **`{module.get('name', '?')}`** ({module.get('symbol_count', 0)} symbols, "
        f"{module.get('file_count', 0)} files){suffix}"
    )


def _modules(facts: Facts, heading: str) -> DocSection:
    ordered = sorted(facts.modules, key=lambda m: m.get("name", ""))
    return listed(heading, [_module_line(m) for m in ordered], "No modules.")


def _entry_point_line(entry: dict[str, Any]) -> str:
    label = f"- `{entry.get('symbol_fq_name', '?')}` ({entry.get('kind', '?')})"
    route = entry.get("route", "")
    return f"{label} `{route}`" if route else label


def _entry_points(facts: Facts, heading: str) -> DocSection:
    citations = [
        Citation(file_path=e["file_path"], symbol_fq_name=e.get("symbol_fq_name", "?"))
        for e in facts.entry_points
        if e.get("file_path")
    ]
    lines = [_entry_point_line(e) for e in facts.entry_points]
    return listed(heading, lines, "No entry points.", citations)


def _key_flows(facts: Facts, heading: str) -> DocSection:
    lines = [
        f"- **{e.get('route', e.get('symbol_fq_name', '?'))}** -> `{e.get('symbol_fq_name', '?')}`"
        for e in facts.entry_points
        if e.get("kind") in _HTTP_KINDS
    ]
    return listed(heading, lines[:10], "No HTTP flows detected.")


def _dependencies(facts: Facts, heading: str) -> DocSection:
    used = {d for module in facts.modules for d in module.get("dependencies", [])}
    external = sorted(used - {m.get("name", "") for m in facts.modules})
    lines = [f"- `{d}`" for d in external[:20]]
    return listed(heading, lines, "No external dependencies.")


def _measured(metric: dict[str, Any]) -> str:
    return f"LOC={metric.get('lines_of_code', 0)}, fan-in={metric.get('fan_in', 0)}"


def _metrics(facts: Facts, heading: str) -> DocSection:
    lines = [
        f"- `{m.get('fq_name', '?')}`: {_measured(m)}, fan-out={m.get('fan_out', 0)}"
        for m in facts.metrics[:10]
    ]
    return listed(heading, lines, "No metrics available.")


def _quick_start(facts: Facts, heading: str) -> DocSection:
    body = (
        "1. Clone the repository\n"
        "2. Build the solution\n"
        "3. Run the application\n\n"
        "_Refer to entry points below for the main startup path._"
    )
    return DocSection(heading=heading, body=body)


def _is_configuration(symbol: dict[str, Any]) -> bool:
    name = symbol.get("name", "").lower()
    return any(word in name for word in _CONFIG_WORDS)


def _configuration(facts: Facts, heading: str) -> DocSection:
    lines = [
        f"- `{s['fq_name']}` in `{s.get('file_path', '')}`"
        for s in facts.symbols
        if _is_configuration(s)
    ]
    return listed(heading, lines[:10], "No configuration classes detected.")


def _known_risks(facts: Facts, heading: str) -> DocSection:
    lines = [
        f"- **`{m.get('fq_name', '?')}`**: {_measured(m)}"
        for m in facts.metrics
        if m.get("fan_in", 0) >= 5 or m.get("lines_of_code", 0) >= 50
    ]
    return listed(heading, lines[:10], "No high-risk symbols detected.")


_BUILDERS: dict[str, Callable[[Facts, str], DocSection]] = {
    SEC_OVERVIEW: _overview,
    SEC_TECH_STACK: _tech_stack,
    SEC_MODULES: _modules,
    SEC_ENTRY_POINTS: _entry_points,
    SEC_KEY_FLOWS: _key_flows,
    SEC_DEPENDENCIES: _dependencies,
    SEC_METRICS: _metrics,
    SEC_HOTSPOTS: _metrics,
    SEC_QUICK_START: _quick_start,
    SEC_CONFIGURATION: _configuration,
    SEC_KNOWN_RISKS: _known_risks,
}


def build_section(key: str, heading: str, facts: Facts) -> DocSection:
    """A section from analysis data; empty if nothing is known about such a section."""
    builder = _BUILDERS.get(key)
    return builder(facts, heading) if builder else DocSection(heading=heading)
