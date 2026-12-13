"""The stored symbols and calls of a snapshot, in the form the engine reviews against."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from eidos.engine.review.index import CodeIndex
from eidos.storage.models import Edge, Symbol


async def load_index(db: AsyncSession, snapshot_id: str) -> CodeIndex:
    index = CodeIndex()
    symbols = await db.execute(
        select(
            Symbol.fq_name,
            Symbol.kind,
            Symbol.name,
            Symbol.file_path,
            Symbol.start_line,
            Symbol.end_line,
        )
        .where(Symbol.snapshot_id == snapshot_id)
        .order_by(Symbol.id)
    )
    for row in symbols.mappings():
        index.symbols[row["fq_name"]] = dict(row)
    calls = await db.execute(
        select(Edge.target_fq_name, Edge.source_fq_name)
        .where(Edge.snapshot_id == snapshot_id, Edge.edge_type == "calls")
        .order_by(Edge.id)
    )
    for target, source in calls:
        index.callers[target].append(source)
    return index
