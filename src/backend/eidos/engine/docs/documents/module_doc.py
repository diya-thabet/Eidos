"""The page of one module."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from eidos.engine.docs.documents.common import TYPE_KINDS, cite, find_summary, in_module, listed
from eidos.engine.docs.documents.graphs import module_local_graph
from eidos.engine.docs.models import Citation, DocSection, DocType, GeneratedDocument
from eidos.engine.docs.templates import (
    SEC_CLASSES,
    SEC_DEPENDENCIES,
    SEC_FILES,
    SEC_INTERNAL,
    SEC_OVERVIEW,
    SEC_PUBLIC_API,
    get_template_sections,
)


@dataclass(frozen=True)
class ModuleFacts:
    name: str
    symbols: list[dict[str, Any]]
    summaries: list[dict[str, Any]]
    files: list[str]
    dependencies: list[str]


def _signature(symbol: dict[str, Any]) -> str:
    return str(symbol.get("signature", symbol.get("name", "")))


def _overview(module: ModuleFacts, heading: str) -> DocSection:
    body = find_summary(module.summaries, "module", module.name) or (
        f"Module `{module.name}` contains "
        f"{len(module.symbols)} symbols across {len(module.files)} files."
    )
    return DocSection(heading=heading, body=body)


def _files(module: ModuleFacts, heading: str) -> DocSection:
    lines = [f"- `{f}`" for f in sorted(module.files)]
    return listed(heading, lines, "No files.", [Citation(file_path=f) for f in module.files])


def _types(module: ModuleFacts, heading: str) -> DocSection:
    types = [s for s in module.symbols if s.get("kind") in TYPE_KINDS]
    lines = [f"- **`{t['fq_name']}`** ({t['kind']}): `{_signature(t)}`" for t in types]
    return listed(heading, lines, "No types.", [cite(t, to_end=True) for t in types])


def _is_public(symbol: dict[str, Any]) -> bool:
    return "public" in symbol.get("modifiers", "")


def _public_api(module: ModuleFacts, heading: str) -> DocSection:
    public = [
        s for s in module.symbols if _is_public(s) and s.get("kind") in ("method", "property")
    ]
    lines = [f"- `{_signature(p)}`" for p in public]
    return listed(heading, lines, "No public API.", [cite(p) for p in public])


def _internal(module: ModuleFacts, heading: str) -> DocSection:
    count = sum(
        1
        for s in module.symbols
        if not _is_public(s) and s.get("kind") in ("method", "property", "field")
    )
    body = f"{count} internal members." if count else "None."
    return DocSection(heading=heading, body=body)


def _dependencies(module: ModuleFacts, heading: str) -> DocSection:
    lines = [f"- `{d}`" for d in sorted(module.dependencies)]
    return listed(heading, lines, "No dependencies.")


_BUILDERS: dict[str, Callable[[ModuleFacts, str], DocSection]] = {
    SEC_OVERVIEW: _overview,
    SEC_FILES: _files,
    SEC_CLASSES: _types,
    SEC_PUBLIC_API: _public_api,
    SEC_INTERNAL: _internal,
    SEC_DEPENDENCIES: _dependencies,
}


def generate_module_doc(
    snapshot_id: str,
    module_name: str,
    symbols: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    summaries: list[dict[str, Any]],
    files: list[str],
    dependencies: list[str],
) -> GeneratedDocument:
    """Generate documentation for a single module/namespace."""
    facts = ModuleFacts(
        module_name, in_module(symbols, module_name), summaries, files, dependencies
    )
    doc = GeneratedDocument(
        doc_type=DocType.MODULE,
        title=f"Module: {module_name}",
        snapshot_id=snapshot_id,
        scope_id=module_name,
    )
    for key, heading in get_template_sections(DocType.MODULE):
        builder = _BUILDERS.get(key)
        doc.sections.append(builder(facts, heading) if builder else DocSection(heading=heading))
    doc.sections.append(module_local_graph(module_name, dependencies))
    return doc
