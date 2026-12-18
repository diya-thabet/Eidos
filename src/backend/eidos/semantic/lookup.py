"""For callers that want the nearest symbols if there are any, and nothing if there cannot be."""

from __future__ import annotations

import asyncio

from sqlalchemy.ext.asyncio import AsyncSession

from eidos.core.config import settings
from eidos.semantic import service
from eidos.semantic.embedder import ModelName, get_embedder


async def by_meaning(
    db: AsyncSession, snapshot_id: str, query: str, limit: int = 5
) -> list[service.Found]:
    """Empty unless search by meaning is on, ready for this snapshot, and the model loads here."""
    if not settings.semantic_search:
        return []
    progress = await service.status(db, snapshot_id, ModelName(settings.semantic_model))
    if progress.state != "ready":
        return []
    embedder = await asyncio.to_thread(get_embedder)
    if embedder is None:
        return []
    return await service.find(db, snapshot_id, embedder, query, limit)
