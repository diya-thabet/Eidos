"""The worker's spare-time job: one batch of vectors, when no analysis is waiting."""

from __future__ import annotations

import asyncio

from eidos.semantic import service
from eidos.semantic.embedder import get_embedder
from eidos.storage import database


async def embed_some() -> bool:
    """One batch for the oldest snapshot that needs it; False if nothing to do or no model."""
    # the first call may download and load the model: not on the event loop
    embedder = await asyncio.to_thread(get_embedder)
    if embedder is None:
        return False
    async with database.async_session() as db:
        return await service.embed_step(db, embedder)
