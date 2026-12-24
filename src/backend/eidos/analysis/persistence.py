"""Store the result of an analysis in the database."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from eidos.engine.graph.graph_builder import CodeGraph
from eidos.storage.models import Dependency as DependencyModel
from eidos.storage.models import Edge, SnapshotMetrics, Symbol

logger = logging.getLogger(__name__)


async def persist_graph(
    db: AsyncSession,
    snapshot_id: str,
    graph: CodeGraph,
    repo_dir: Path | None = None,
) -> None:
    """
    Persist all symbols and edges from a CodeGraph to the database.

    Also attempts to link edges to symbol IDs for efficient joins.
    If repo_dir is provided, extracts source code snippets for each symbol.
    """
    # what was measured on an earlier graph no longer holds
    await db.execute(delete(SnapshotMetrics).where(SnapshotMetrics.snapshot_id == snapshot_id))

    # Pre-read source files for snippet extraction
    _file_cache: dict[str, list[str]] = {}

    def _get_source(file_path: str, start: int, end: int) -> str:
        """Read source lines for a symbol (cached per file)."""
        if not repo_dir:
            return ""
        if file_path not in _file_cache:
            full = repo_dir / file_path
            try:
                text = full.read_text(encoding="utf-8", errors="replace")
                _file_cache[file_path] = text.splitlines()
            except (OSError, ValueError):
                _file_cache[file_path] = []
        lines = _file_cache[file_path]
        # Limit to 200 lines max per symbol
        s = max(0, start - 1)
        e = min(len(lines), s + 200, end)
        return "\n".join(lines[s:e])

    # Build fq_name -> file_id lookup from existing file records
    fq_to_symbol_id: dict[str, int] = {}

    # Persist symbols
    for sym in graph.symbols.values():
        source_snippet = _get_source(sym.file_path, sym.start_line, sym.end_line)
        db_symbol = Symbol(
            snapshot_id=snapshot_id,
            kind=sym.kind.value,
            name=sym.name,
            fq_name=sym.fq_name,
            file_path=sym.file_path,
            start_line=sym.start_line,
            end_line=sym.end_line,
            namespace=sym.namespace,
            parent_fq_name=sym.parent_fq_name,
            signature=sym.signature,
            modifiers=",".join(sym.modifiers),
            return_type=sym.return_type,
            source_code=source_snippet,
            cyclomatic_complexity=sym.cyclomatic_complexity,
            cognitive_complexity=sym.cognitive_complexity,
            metadata_json=json.dumps(
                {
                    "parameters": sym.parameters,
                    "base_types": sym.base_types,
                    "doc_comment": sym.doc_comment,
                    "structural_fingerprint": sym.structural_fingerprint,
                }
            ),
        )
        db.add(db_symbol)
        await db.flush()  # get the auto-generated ID
        fq_to_symbol_id[sym.fq_name] = db_symbol.id

    # Persist edges with resolved symbol IDs where possible
    for edge in graph.edges:
        src_id = fq_to_symbol_id.get(edge.source_fq_name)
        tgt_id = fq_to_symbol_id.get(edge.target_fq_name)
        db_edge = Edge(
            snapshot_id=snapshot_id,
            source_symbol_id=src_id,
            target_symbol_id=tgt_id,
            source_fq_name=edge.source_fq_name,
            target_fq_name=edge.target_fq_name,
            edge_type=edge.edge_type.value,
            file_path=edge.file_path,
            line=edge.line,
        )
        db.add(db_edge)

    await db.flush()
    logger.info(
        "Persisted %d symbols and %d edges for snapshot %s",
        len(fq_to_symbol_id),
        len(graph.edges),
        snapshot_id,
    )

    # Persist dependencies
    for dep in getattr(graph, "dependencies", []):
        db.add(
            DependencyModel(
                snapshot_id=snapshot_id,
                name=dep.name,
                version=dep.version,
                ecosystem=dep.ecosystem,
                file_path=dep.file_path,
                is_dev=dep.is_dev,
                is_pinned=dep.is_pinned,
            )
        )
    if graph.dependencies:
        await db.flush()
        logger.info(
            "Persisted %d dependencies for snapshot %s",
            len(graph.dependencies),
            snapshot_id,
        )
