"""A guide for someone new to the code."""

from __future__ import annotations

from typing import Any

from eidos.engine.docs.documents.common import find_summary, listed
from eidos.engine.docs.documents.overview_sections import Facts
from eidos.engine.docs.models import Citation, DocSection, DocType, GeneratedDocument

_CONFIG_WORDS = ("config", "settings", "env")
_FIRST_STEPS = (
    "1. Read the Architecture doc to understand the high-level design\n"
    "2. Pick a module from the structure table above\n"
    "3. Read its module doc for implementation details\n"
    "4. Look at the entry points to understand request flow\n"
    "5. Run the test suite to verify your setup"
)


def _welcome(facts: Facts) -> DocSection:
    files = len({s.get("file_path", "") for s in facts.symbols})
    body = (
        f"Welcome to the project! This guide helps new contributors get started.\n\n"
        f"The codebase contains **{len(facts.symbols)}** symbols across "
        f"**{files}** files organized into **{len(facts.modules)}** modules."
    )
    return DocSection(heading="Welcome", body=body)


def _setup(facts: Facts) -> DocSection:
    paths = {s.get("file_path", "") for s in facts.symbols}
    found = sorted(p for p in paths if any(word in p.lower() for word in _CONFIG_WORDS))[:5]
    lines = ["Check the following configuration files:", ""] + [f"- `{p}`" for p in found]
    return listed(
        "Setup & Installation",
        lines if found else [],
        "No configuration files detected. Check the project README.",
        [Citation(file_path=p) for p in found],
    )


def _short(text: str) -> str:
    return text[:60] + "..." if len(text) > 60 else text


def _structure_row(module: dict[str, Any], summaries: list[dict[str, Any]]) -> str:
    description = _short(find_summary(summaries, "module", module.get("name", "")))
    return (
        f"| `{module.get('name', '')}` | {module.get('file_count', 0)} | "
        f"{module.get('symbol_count', 0)} | {description} |"
    )


def _structure(facts: Facts) -> DocSection:
    largest = sorted(facts.modules, key=lambda m: m.get("symbol_count", 0), reverse=True)[:15]
    lines = [
        "| Module | Files | Symbols | Description |",
        "|--------|-------|---------|-------------|",
    ] + [_structure_row(m, facts.summaries) for m in largest]
    return listed("Project Structure", lines, "")


def _entry_points(facts: Facts) -> DocSection:
    shown = facts.entry_points[:10]
    lines = [f"- `{e.get('symbol_fq_name', '')}` ({e.get('kind', '')})" for e in shown]
    citations = [
        Citation(
            file_path=e.get("file_path", ""),
            symbol_fq_name=e.get("symbol_fq_name", ""),
            start_line=e.get("line", 0),
        )
        for e in shown
    ]
    return listed("Entry Points", lines, "No entry points detected.", citations)


def _flow_lines(name: str, edges: list[dict[str, Any]]) -> list[str]:
    callees = [e.get("target_fq_name", "") for e in edges if e.get("source_fq_name") == name][:5]
    if not callees:
        return []
    return [f"**{name}** calls:", *(f"  - `{c}`" for c in callees), ""]


def _key_flows(facts: Facts) -> DocSection:
    lines = [
        line
        for e in facts.entry_points[:5]
        for line in _flow_lines(e.get("symbol_fq_name", ""), facts.edges)
    ]
    return listed("Key Flows", lines, "No flow data available.")


def _where(facts: Facts) -> DocSection:
    ordered = sorted(facts.modules, key=lambda m: m.get("name", ""))[:15]
    lines = [f"- **{m.get('name', '')}**: `{(m.get('files') or [''])[0]}`" for m in ordered]
    return listed("Where to Find Things", lines, "See module list above.")


def generate_onboarding(
    snapshot_id: str,
    symbols: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    modules: list[dict[str, Any]],
    summaries: list[dict[str, Any]],
    entry_points: list[dict[str, Any]],
    metrics: list[dict[str, Any]],
) -> GeneratedDocument:
    """Generate an onboarding/getting-started guide."""
    facts = Facts(symbols, edges, modules, summaries, entry_points, metrics)
    first_steps = DocSection(heading="First Steps for Contributors", body=_FIRST_STEPS)
    builders = (_welcome, _setup, _structure, _entry_points, _key_flows, _where)
    return GeneratedDocument(
        doc_type=DocType.ONBOARDING,
        title="Onboarding Guide",
        snapshot_id=snapshot_id,
        sections=[*(build(facts) for build in builders), first_steps],
        metadata={
            "total_symbols": len(symbols),
            "total_modules": len(modules),
            "entry_points_count": len(entry_points),
        },
    )
