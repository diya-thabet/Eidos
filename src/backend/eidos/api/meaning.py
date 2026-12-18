"""Search by meaning: find symbols by what they do, not by what they are called (ADR 0004)."""

from __future__ import annotations

import asyncio
from typing import Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from eidos.api.dependencies import verify_snapshot
from eidos.api.search import SearchHit
from eidos.auth.scopes import require_scope
from eidos.core.config import settings
from eidos.semantic import service
from eidos.semantic.embedder import ModelName, get_embedder
from eidos.storage.database import get_db
from eidos.storage.models import RepoSnapshot

router = APIRouter(dependencies=[Depends(require_scope("read:analysis"))])


class MeaningResults(BaseModel):
    """`unavailable`: no model here. `preparing`: `done` of `total` symbols are ready."""

    state: Literal["unavailable", "preparing", "ready"]
    done: int = 0
    total: int = 0
    hits: list[SearchHit] = []


@router.get(
    "/{repo_id}/snapshots/{snapshot_id}/search/meaning",
    response_model=MeaningResults,
    summary="Find symbols by meaning",
    description=(
        "Nearest symbols to the question, a symbol named like it first. Only once every symbol "
        "has a vector: before that it says how far along it is and returns nothing, never a "
        "word search."
    ),
)
async def search_by_meaning(
    repo_id: str,
    snapshot_id: str,
    q: str = Query(..., min_length=1, max_length=500),
    limit: int = Query(20, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    _snap: RepoSnapshot = Depends(verify_snapshot),
) -> MeaningResults:
    if not settings.semantic_search:
        return MeaningResults(state="unavailable")
    # the name is enough to count; the model is loaded only to answer
    progress = await service.status(db, snapshot_id, ModelName(settings.semantic_model))
    if progress.state != "ready":
        return MeaningResults(state="preparing", done=progress.done, total=progress.total)
    embedder = await asyncio.to_thread(get_embedder)
    if embedder is None:
        return MeaningResults(state="unavailable")
    found = await service.find(db, snapshot_id, embedder, q, limit)
    return MeaningResults(
        state="ready",
        done=progress.done,
        total=progress.total,
        hits=[_hit(each) for each in found],
    )


def _hit(found: service.Found) -> SearchHit:
    return SearchHit(
        entity_type="symbol",
        entity_id=found.fq_name,
        title=f"{found.kind}: {found.fq_name}",
        snippet=found.signature or f"{found.kind} {found.name}",
        file_path=found.file_path,
        score=found.score,
        metadata={"kind": found.kind, "start_line": found.start_line, "end_line": found.end_line},
    )
