"""What a stored snapshot measures: the numbers behind health scores and quality gates."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from eidos.analysis.loading import load_graph
from eidos.engine.rules.code_health import run_health_check
from eidos.engine.rules.scoring import graph_metrics
from eidos.storage.models import CoverageReport


async def coverage_percent(db: AsyncSession, snapshot_id: str) -> float:
    """The uploaded test coverage of a snapshot, 0 if none was uploaded."""
    result = await db.execute(
        select(CoverageReport.overall_percent).where(CoverageReport.snapshot_id == snapshot_id)
    )
    return result.scalar_one_or_none() or 0.0


async def snapshot_metrics(db: AsyncSession, snapshot_id: str) -> dict[str, Any]:
    """Run the rules on the stored graph and count what they found."""
    graph = await load_graph(db, snapshot_id)
    metrics = graph_metrics(graph, run_health_check(graph).findings)
    metrics["coverage_percent"] = await coverage_percent(db, snapshot_id)
    return metrics
