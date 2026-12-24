"""API endpoints for health score and history."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from eidos.analysis.metrics import snapshot_metrics
from eidos.api.dependencies import require_analysed, verify_snapshot
from eidos.auth.scopes import require_scope
from eidos.engine.rules.health_score import compute_health_score
from eidos.storage.database import get_db
from eidos.storage.models import (
    HealthScoreHistory,
    RepoSnapshot,
)

router = APIRouter(dependencies=[Depends(require_scope("read:analysis"))])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------


class CategoryScoreOut(BaseModel):
    category: str
    score: float
    weight: int
    weighted_score: float
    details: str


class HealthScoreOut(BaseModel):
    snapshot_id: str
    overall: float
    grade: str
    categories: list[CategoryScoreOut]
    total_findings: int
    error_count: int
    warning_count: int
    computed_at: str


class HealthHistoryItem(BaseModel):
    snapshot_id: str
    overall: float
    grade: str
    total_findings: int
    computed_at: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Compute / Get health score
# ---------------------------------------------------------------------------


@router.get(
    "/{repo_id}/snapshots/{snapshot_id}/health-score",
    response_model=HealthScoreOut,
    summary="Get or compute health score for a snapshot",
)
async def get_health_score(
    repo_id: str,
    snapshot_id: str,
    recompute: bool = Query(False, description="No effect: the score is always up to date"),
    db: AsyncSession = Depends(get_db),
    _snapshot: RepoSnapshot = Depends(verify_snapshot),
) -> HealthScoreOut:
    """The health score. The rules run once per snapshot; coverage uploaded since counts."""
    require_analysed(_snapshot)
    # Compute
    metrics = await snapshot_metrics(db, snapshot_id)
    score = compute_health_score(metrics)

    cats_json = json.dumps(
        [
            {
                "category": c.category,
                "score": c.score,
                "weight": c.weight,
                "weighted_score": c.weighted_score,
                "details": c.details,
            }
            for c in score.categories
        ]
    )

    # Upsert
    result = await db.execute(
        select(HealthScoreHistory).where(
            HealthScoreHistory.snapshot_id == snapshot_id,
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        existing.overall = score.overall
        existing.grade = score.grade
        existing.category_scores_json = cats_json
        existing.total_findings = score.total_findings
        existing.error_count = score.error_count
        existing.warning_count = score.warning_count
    else:
        db.add(
            HealthScoreHistory(
                snapshot_id=snapshot_id,
                overall=score.overall,
                grade=score.grade,
                category_scores_json=cats_json,
                total_findings=score.total_findings,
                error_count=score.error_count,
                warning_count=score.warning_count,
            )
        )
    await db.commit()

    from datetime import UTC, datetime

    return HealthScoreOut(
        snapshot_id=snapshot_id,
        overall=score.overall,
        grade=score.grade,
        categories=[
            CategoryScoreOut(
                category=c.category,
                score=c.score,
                weight=c.weight,
                weighted_score=c.weighted_score,
                details=c.details,
            )
            for c in score.categories
        ],
        total_findings=score.total_findings,
        error_count=score.error_count,
        warning_count=score.warning_count,
        computed_at=datetime.now(UTC).isoformat(),
    )


# ---------------------------------------------------------------------------
# Health history
# ---------------------------------------------------------------------------


@router.get(
    "/{repo_id}/health-history",
    response_model=list[HealthHistoryItem],
    summary="Health score history across snapshots",
)
async def health_history(
    repo_id: str,
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[HealthHistoryItem]:
    """Return health scores for all snapshots in a repo, newest first."""
    result = await db.execute(
        select(HealthScoreHistory, RepoSnapshot)
        .join(RepoSnapshot, RepoSnapshot.id == HealthScoreHistory.snapshot_id)
        .where(RepoSnapshot.repo_id == repo_id)
        .order_by(RepoSnapshot.created_at.desc())
        .limit(limit)
    )
    return [
        HealthHistoryItem(
            snapshot_id=h.snapshot_id,
            overall=h.overall,
            grade=h.grade,
            total_findings=h.total_findings,
            computed_at=h.computed_at.isoformat(),
        )
        for h, _ in result.all()
    ]
