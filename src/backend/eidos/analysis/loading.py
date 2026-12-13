"""Read an analysis back from the database, the counterpart of `persistence`.

Every server feature that needs the whole graph reads it here, so that none of them
judges a poorer copy of the code than the one that was analysed.
"""

from __future__ import annotations

import json
from enum import StrEnum
from typing import TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from eidos.engine.dependency_parser import DependencyInfo
from eidos.engine.graph.graph_builder import CodeGraph
from eidos.engine.graph.models import EdgeInfo, EdgeType, FileAnalysis, SymbolInfo, SymbolKind
from eidos.storage.models import Dependency, Edge, Symbol

_Kind = TypeVar("_Kind", bound=StrEnum)


async def load_graph(db: AsyncSession, snapshot_id: str) -> CodeGraph:
    """The graph of a snapshot, with its calls as the analysis resolved them."""
    graph = CodeGraph()
    symbols = await db.execute(
        select(Symbol).where(Symbol.snapshot_id == snapshot_id).order_by(Symbol.id)
    )
    for row in symbols.scalars():
        symbol = _symbol(row)
        graph.symbols[symbol.fq_name] = symbol
        analysis = graph.files.setdefault(row.file_path, FileAnalysis(row.file_path, ""))
        analysis.namespace = analysis.namespace or symbol.namespace
        analysis.symbols.append(symbol)

    edges = await db.execute(select(Edge).where(Edge.snapshot_id == snapshot_id).order_by(Edge.id))
    for edge in edges.scalars():
        info = EdgeInfo(
            source_fq_name=edge.source_fq_name,
            target_fq_name=edge.target_fq_name,
            edge_type=_known(EdgeType, edge.edge_type, EdgeType.USES),
            file_path=edge.file_path or "",
            line=edge.line or 0,
        )
        graph.edges.append(info)
        if info.edge_type == EdgeType.IMPORTS and info.file_path:
            analysis = graph.files.setdefault(info.file_path, FileAnalysis(info.file_path, ""))
            analysis.using_directives.append(info.target_fq_name)
            # a file of imports only has no symbol to say which namespace it is
            if info.source_fq_name != info.file_path:
                analysis.namespace = analysis.namespace or info.source_fq_name

    dependencies = await db.execute(
        select(Dependency).where(Dependency.snapshot_id == snapshot_id).order_by(Dependency.id)
    )
    graph.dependencies = [
        DependencyInfo(
            name=d.name,
            version=d.version,
            ecosystem=d.ecosystem,
            file_path=d.file_path,
            is_dev=d.is_dev,
            is_pinned=d.is_pinned,
        )
        for d in dependencies.scalars()
    ]

    # what stayed open when the code was analysed must not be guessed at again without receivers
    graph.finalize(resolve_calls=False)
    return graph


def _known(kinds: type[_Kind], value: str, otherwise: _Kind) -> _Kind:
    """Rows written by an import or an older version may name a kind that no longer exists."""
    try:
        return kinds(value)
    except ValueError:
        return otherwise


def _symbol(row: Symbol) -> SymbolInfo:
    extra = json.loads(row.metadata_json) if row.metadata_json else {}
    modified = row.last_modified_at
    return SymbolInfo(
        name=row.name,
        kind=_known(SymbolKind, row.kind, SymbolKind.METHOD),
        fq_name=row.fq_name,
        file_path=row.file_path,
        start_line=row.start_line,
        end_line=row.end_line,
        namespace=row.namespace or "",
        parent_fq_name=row.parent_fq_name,
        signature=row.signature or "",
        modifiers=row.modifiers.split(",") if row.modifiers else [],
        parameters=extra.get("parameters", []),
        return_type=row.return_type or "",
        base_types=extra.get("base_types", []),
        doc_comment=extra.get("doc_comment", ""),
        structural_fingerprint=extra.get("structural_fingerprint", ""),
        cyclomatic_complexity=row.cyclomatic_complexity,
        cognitive_complexity=row.cognitive_complexity,
        last_author=row.last_author,
        last_modified_at=modified.isoformat() if modified else None,
        author_count=row.author_count,
        commit_count=row.commit_count,
    )
