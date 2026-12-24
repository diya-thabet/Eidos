"""What a stored snapshot measures: the numbers behind health scores and quality gates."""

from __future__ import annotations

import asyncio
import hashlib
import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

import eidos.engine
from eidos.analysis.loading import load_graph
from eidos.engine.graph.graph_builder import CodeGraph
from eidos.engine.rules.code_health import run_health_check
from eidos.engine.rules.scoring import graph_metrics
from eidos.storage.models import CoverageReport, RepoSnapshot, SnapshotMetrics, SnapshotStatus

_ENGINE = Path(eidos.engine.__file__).parent


async def coverage_percent(db: AsyncSession, snapshot_id: str) -> float:
    """The uploaded test coverage of a snapshot, 0 if none was uploaded."""
    result = await db.execute(
        select(CoverageReport.overall_percent).where(CoverageReport.snapshot_id == snapshot_id)
    )
    return result.scalar_one_or_none() or 0.0


@lru_cache(maxsize=1)
def engine_fingerprint(folder: Path = _ENGINE) -> str:
    """Changes with any line of the rules, so nobody has to remember to raise a version."""
    digest = hashlib.sha256()
    for path in sorted(folder.rglob("*.py")):
        digest.update(path.relative_to(folder).as_posix().encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


async def snapshot_metrics(db: AsyncSession, snapshot_id: str) -> dict[str, Any]:
    """What the rules count on the stored graph. They run once: committing keeps the result."""
    metrics = await _kept(db, snapshot_id)
    if metrics is None:
        graph = await load_graph(db, snapshot_id)
        # seconds of work on a large repository: others must not wait for it
        metrics = await asyncio.to_thread(_measure, graph)
        await _keep(db, snapshot_id, metrics)
    # not kept: coverage may be uploaded at any time
    return {**metrics, "coverage_percent": await coverage_percent(db, snapshot_id)}


def _measure(graph: CodeGraph) -> dict[str, Any]:
    return graph_metrics(graph, run_health_check(graph).findings)


async def _kept(db: AsyncSession, snapshot_id: str) -> dict[str, Any] | None:
    text = await db.scalar(
        select(SnapshotMetrics.metrics_json).where(
            SnapshotMetrics.snapshot_id == snapshot_id,
            SnapshotMetrics.engine == engine_fingerprint(),
        )
    )
    return json.loads(text) if text else None


async def _keep(db: AsyncSession, snapshot_id: str, metrics: dict[str, Any]) -> None:
    status = await db.scalar(select(RepoSnapshot.status).where(RepoSnapshot.id == snapshot_id))
    if status != SnapshotStatus.completed:
        return
    values = {"engine": engine_fingerprint(), "metrics_json": json.dumps(metrics)}
    # two requests may have measured at the same time
    await db.execute(
        insert(SnapshotMetrics)
        .values(snapshot_id=snapshot_id, **values)
        .on_conflict_do_update(index_elements=[SnapshotMetrics.snapshot_id], set_=values)
    )
