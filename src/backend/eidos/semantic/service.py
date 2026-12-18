"""Making, counting and searching the vectors. All the SQL of search by meaning is here."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from eidos.semantic.document import is_test, symbol_document
from eidos.semantic.embedder import Embedder, Named
from eidos.storage.models import RepoSnapshot, SnapshotStatus, Symbol, SymbolEmbedding

BATCH = 64

_LOCK = text("SELECT pg_try_advisory_xact_lock(hashtextextended(:key, 0))")
_INSERT = text(
    "INSERT INTO symbol_embeddings (symbol_id, snapshot_id, model, embedding) "
    "VALUES (:symbol_id, :snapshot_id, :model, CAST(:embedding AS vector)) ON CONFLICT DO NOTHING"
)
_NEAREST = text(
    "SELECT s.fq_name, s.name, s.kind, s.file_path, s.start_line, s.end_line, s.signature, "
    "1 - (e.embedding <=> CAST(:query AS vector)) AS score "
    "FROM symbol_embeddings e JOIN symbols s ON s.id = e.symbol_id "
    "WHERE e.snapshot_id = :snapshot_id AND e.model = :model "
    "ORDER BY e.embedding <=> CAST(:query AS vector), s.id LIMIT :limit"
)


@dataclass
class MeaningStatus:
    """`unavailable`: no model here. `preparing`: `done` of `total` have vectors. `ready`."""

    state: str
    done: int = 0
    total: int = 0


@dataclass
class Found:
    """A symbol, with how close it is to the question (1 is the same)."""

    fq_name: str
    name: str
    kind: str
    file_path: str
    start_line: int
    end_line: int
    signature: str
    score: float


def _found(row: Any, score: float) -> Found:
    return Found(
        fq_name=row.fq_name,
        name=row.name,
        kind=row.kind,
        file_path=row.file_path,
        start_line=row.start_line,
        end_line=row.end_line,
        signature=row.signature,
        score=score,
    )


def _literal(vector: list[float]) -> str:
    return "[" + ",".join(f"{x:.7g}" for x in vector) + "]"


async def embed_step(
    db: AsyncSession, embedder: Embedder, batch: int = BATCH, only: str | None = None
) -> bool:
    """Embeds one batch of the oldest finished snapshot that still needs it; False if none does.

    A batch is committed on its own: a stopped worker loses at most one, the next carries on.
    """
    for snapshot_id in await _wanting(db, embedder.model, only):
        if await db.scalar(_LOCK, {"key": f"meaning:{snapshot_id}"}):
            await _embed_batch(db, embedder, snapshot_id, batch)
            await db.commit()
            return True
    await db.rollback()
    return False


async def _wanting(db: AsyncSession, model: str, only: str | None) -> list[str]:
    query = (
        select(RepoSnapshot.id)
        .where(
            RepoSnapshot.status == SnapshotStatus.completed,
            RepoSnapshot.semantic_model.is_distinct_from(model),
        )
        .order_by(RepoSnapshot.created_at, RepoSnapshot.id)
    )
    if only is not None:
        query = query.where(RepoSnapshot.id == only)
    return list(await db.scalars(query))


async def _embed_batch(db: AsyncSession, embedder: Embedder, snapshot_id: str, batch: int) -> None:
    await db.execute(
        text("DELETE FROM symbol_embeddings WHERE snapshot_id = :s AND model <> :m"),
        {"s": snapshot_id, "m": embedder.model},
    )
    missing = await _missing(db, snapshot_id, embedder.model)
    chosen = missing[:batch]
    if chosen:
        rows = await db.execute(
            select(Symbol.id, Symbol.name, Symbol.fq_name, Symbol.source_code).where(
                Symbol.id.in_(chosen)
            )
        )
        found = rows.all()
        documents = [symbol_document(r.name, r.fq_name, r.source_code) for r in found]
        vectors = await asyncio.to_thread(embedder.embed_documents, documents)
        await db.execute(
            _INSERT,
            [
                {
                    "symbol_id": r.id,
                    "snapshot_id": snapshot_id,
                    "model": embedder.model,
                    "embedding": _literal(vector),
                }
                for r, vector in zip(found, vectors, strict=True)
            ],
        )
    if len(missing) <= batch:
        snapshot = await db.get(RepoSnapshot, snapshot_id)
        if snapshot is not None:
            snapshot.semantic_model = embedder.model


async def _missing(db: AsyncSession, snapshot_id: str, model: str) -> list[int]:
    """Ids of the symbols that have no vector yet, test code left out."""
    done = select(SymbolEmbedding.symbol_id).where(
        SymbolEmbedding.snapshot_id == snapshot_id, SymbolEmbedding.model == model
    )
    rows = await db.execute(
        select(Symbol.id, Symbol.fq_name)
        .where(Symbol.snapshot_id == snapshot_id, Symbol.id.not_in(done))
        .order_by(Symbol.id)
    )
    return [r.id for r in rows if not is_test(r.fq_name)]


async def status(db: AsyncSession, snapshot_id: str, embedder: Named | None) -> MeaningStatus:
    if embedder is None:
        return MeaningStatus("unavailable")
    names = await db.scalars(select(Symbol.fq_name).where(Symbol.snapshot_id == snapshot_id))
    total = sum(1 for name in names if not is_test(name))
    done = int(
        await db.scalar(
            select(func.count())
            .select_from(SymbolEmbedding)
            .where(
                SymbolEmbedding.snapshot_id == snapshot_id, SymbolEmbedding.model == embedder.model
            )
        )
        or 0
    )
    snapshot = await db.get(RepoSnapshot, snapshot_id)
    ready = snapshot is not None and snapshot.semantic_model == embedder.model
    return MeaningStatus("ready" if ready else "preparing", done, total)


async def find(
    db: AsyncSession, snapshot_id: str, embedder: Embedder, query: str, limit: int
) -> list[Found]:
    """A symbol named like the query first (the order that passed), then the nearest."""
    named = await db.execute(
        select(Symbol)
        .where(Symbol.snapshot_id == snapshot_id, func.lower(Symbol.name) == query.lower())
        .order_by(Symbol.id)
    )
    exact = [_found(s, 1.0) for s in named.scalars() if not is_test(s.fq_name)][:limit]
    vector = await asyncio.to_thread(embedder.embed_query, query)
    rows = await db.execute(
        _NEAREST,
        {
            "query": _literal(vector),
            "snapshot_id": snapshot_id,
            "model": embedder.model,
            "limit": limit + len(exact),
        },
    )
    seen = {each.fq_name for each in exact}
    return (exact + [_found(r, float(r.score)) for r in rows if r.fq_name not in seen])[:limit]
