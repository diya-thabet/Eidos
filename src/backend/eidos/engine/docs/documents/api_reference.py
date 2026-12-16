"""The public types and methods of one module."""

from __future__ import annotations

from typing import Any

from eidos.engine.docs.documents.common import TYPE_KINDS, cite, find_summary, in_module, listed
from eidos.engine.docs.models import DocSection, DocType, GeneratedDocument


def _by_name(symbols: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(symbols, key=lambda s: s.get("fq_name", ""))


def _summary_of(symbol: dict[str, Any], summaries: list[dict[str, Any]]) -> str:
    return find_summary(summaries, "symbol", symbol.get("fq_name", ""))


def _type_lines(symbol: dict[str, Any], summaries: list[dict[str, Any]]) -> list[str]:
    summary = _summary_of(symbol, summaries)
    description = f" — {summary}" if summary else ""
    return [
        f"### `{symbol['fq_name']}`\n\n**Kind**: {symbol.get('kind', 'class')}{description}\n",
        f"**Source**: `{symbol.get('file_path', '')}#L{symbol.get('start_line', 0)}`\n",
    ]


def _method_line(symbol: dict[str, Any], summaries: list[dict[str, Any]]) -> str:
    summary = _summary_of(symbol, summaries)
    description = f"\n  {summary}" if summary else ""
    return f"- **`{symbol.get('signature', symbol.get('name', ''))}`**{description}"


def _overview(module_name: str, types: int, functions: int) -> DocSection:
    body = (
        f"Public API documentation for module `{module_name}`.\n\n"
        f"- **{types}** classes/types\n"
        f"- **{functions}** public methods/functions"
    )
    return DocSection(heading="API Reference Overview", body=body)


def _types_section(types: list[dict[str, Any]], summaries: list[dict[str, Any]]) -> DocSection:
    ordered = _by_name(types)
    lines = [line for t in ordered for line in _type_lines(t, summaries)]
    citations = [cite(t, to_end=True) for t in ordered]
    return listed("Classes & Types", lines, "No public types.", citations)


def _methods_section(
    functions: list[dict[str, Any]], summaries: list[dict[str, Any]]
) -> DocSection:
    ordered = _by_name(functions)
    lines = [_method_line(f, summaries) for f in ordered]
    return listed("Public Methods", lines, "No public methods.", [cite(f) for f in ordered])


def _parameters_section(functions: list[dict[str, Any]]) -> DocSection:
    lines = [f"- `{f['signature']}`" for f in functions[:20] if f.get("signature")]
    return listed("Parameters & Return Types", lines, "No parameter info available.")


def generate_api_reference(
    snapshot_id: str,
    module_name: str,
    symbols: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    summaries: list[dict[str, Any]],
) -> GeneratedDocument:
    """Generate API reference documentation for a module."""
    members = in_module(symbols, module_name)
    types = [s for s in members if s.get("kind") in TYPE_KINDS]
    functions = [
        s
        for s in members
        if s.get("kind") in ("function", "method") and "public" in s.get("modifiers", "")
    ]
    return GeneratedDocument(
        doc_type=DocType.API_REFERENCE,
        title=f"API Reference: {module_name}",
        snapshot_id=snapshot_id,
        scope_id=module_name,
        sections=[
            _overview(module_name, len(types), len(functions)),
            _types_section(types, summaries),
            _methods_section(functions, summaries),
            _parameters_section(functions),
        ],
        metadata={
            "module": module_name,
            "types_count": len(types),
            "methods_count": len(functions),
        },
    )
