"""
Deterministic document generator.

Builds ``GeneratedDocument`` objects from code graph data, summaries,
and analysis results. All content is factual -- LLM narration is
handled separately by the orchestrator.

The documents about a whole code base are here; the others are in ``documents``.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from eidos.engine.docs.documents.api_reference import generate_api_reference
from eidos.engine.docs.documents.changelog import generate_changelog
from eidos.engine.docs.documents.dependency_map import generate_dependency_map
from eidos.engine.docs.documents.flow_doc import generate_flow_doc
from eidos.engine.docs.documents.graphs import module_graph
from eidos.engine.docs.documents.module_doc import generate_module_doc
from eidos.engine.docs.documents.onboarding import generate_onboarding
from eidos.engine.docs.documents.overview_sections import Facts, build_section
from eidos.engine.docs.models import DocSection, DocType, GeneratedDocument
from eidos.engine.docs.templates import get_template_sections

__all__ = [
    "generate_api_reference",
    "generate_architecture",
    "generate_changelog",
    "generate_dependency_map",
    "generate_flow_doc",
    "generate_module_doc",
    "generate_onboarding",
    "generate_readme",
    "generate_runbook",
]


def _from_template(
    doc_type: DocType, title: str, snapshot_id: str, facts: Facts
) -> GeneratedDocument:
    sections = [
        build_section(key, heading, facts) for key, heading in get_template_sections(doc_type)
    ]
    return GeneratedDocument(
        doc_type=doc_type, title=title, snapshot_id=snapshot_id, sections=sections
    )


def _relationships(edges: list[dict[str, Any]]) -> DocSection:
    """Summarize relationship types as a compact architecture section."""
    counts = Counter(e.get("edge_type", "unknown") for e in edges)
    lines = [f"- **{kind}**: {count} relationships" for kind, count in counts.most_common()]
    body = "\n".join(lines) if lines else "No relationships detected."
    return DocSection(heading="Relationship Inventory", body=body)


def generate_readme(
    snapshot_id: str,
    symbols: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    modules: list[dict[str, Any]],
    summaries: list[dict[str, Any]],
    entry_points: list[dict[str, Any]],
    metrics: list[dict[str, Any]],
) -> GeneratedDocument:
    """Generate a README document for the entire codebase."""
    facts = Facts(symbols, edges, modules, summaries, entry_points, metrics)
    doc = _from_template(DocType.README, "README", snapshot_id, facts)
    doc.metadata = {
        "total_symbols": len(symbols),
        "total_edges": len(edges),
        "total_modules": len(modules),
    }
    doc.sections.append(module_graph(modules))
    return doc


def generate_architecture(
    snapshot_id: str,
    symbols: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    modules: list[dict[str, Any]],
    summaries: list[dict[str, Any]],
    entry_points: list[dict[str, Any]],
    metrics: list[dict[str, Any]],
) -> GeneratedDocument:
    """Generate an architecture document."""
    facts = Facts(symbols, edges, modules, summaries, entry_points, metrics)
    doc = _from_template(DocType.ARCHITECTURE, "Architecture", snapshot_id, facts)
    doc.sections += [module_graph(modules), _relationships(edges)]
    return doc


def generate_runbook(
    snapshot_id: str,
    symbols: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    modules: list[dict[str, Any]],
    summaries: list[dict[str, Any]],
    entry_points: list[dict[str, Any]],
    metrics: list[dict[str, Any]],
) -> GeneratedDocument:
    """Generate a runbook/operations document."""
    facts = Facts(symbols, edges, modules, summaries, entry_points, metrics)
    return _from_template(DocType.RUNBOOK, "Runbook", snapshot_id, facts)
