"""The rules run once per snapshot, and again when they changed or the analysis did."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Iterator
from typing import Any
from unittest.mock import patch

import pytest
import pytest_asyncio
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from eidos import worker
from eidos.analysis import metrics as measured
from eidos.analysis.metrics import engine_fingerprint, measure_some, snapshot_metrics
from eidos.analysis.persistence import persist_graph
from eidos.engine.graph.graph_builder import CodeGraph
from eidos.engine.graph.models import SymbolInfo, SymbolKind
from eidos.storage.database import async_session
from eidos.storage.models import (
    CoverageReport,
    HealthScoreHistory,
    RepoSnapshot,
    SnapshotStatus,
)
from tests.conftest import add_snapshots, create_tables, drop_tables


def _graph(*names: str) -> CodeGraph:
    graph = CodeGraph()
    for name in names:
        graph.symbols[name] = SymbolInfo(name, SymbolKind.METHOD, name, "shop.py", 1, 3)
    graph.finalize()
    return graph


@pytest_asyncio.fixture
async def db() -> AsyncIterator[AsyncSession]:
    await drop_tables()
    await create_tables()
    await add_snapshots("s1")
    async with async_session() as session:
        snapshot = await session.get(RepoSnapshot, "s1")
        assert snapshot
        snapshot.status = SnapshotStatus.completed
        await persist_graph(session, "s1", _graph("one"))
        await session.commit()
        yield session
    await drop_tables()


@pytest.fixture
def runs() -> Iterator[Any]:
    with patch.object(measured, "run_health_check", wraps=measured.run_health_check) as spy:
        yield spy


async def test_the_rules_run_once(db: AsyncSession, runs: Any) -> None:
    first = await snapshot_metrics(db, "s1")
    second = await snapshot_metrics(db, "s1")

    assert first == second
    assert first["total_methods"] == 1
    assert runs.call_count == 1


async def test_another_session_sees_what_was_measured(db: AsyncSession, runs: Any) -> None:
    await snapshot_metrics(db, "s1")
    await db.commit()
    async with async_session() as other:
        await snapshot_metrics(other, "s1")

    assert runs.call_count == 1


async def test_changed_rules_measure_again(db: AsyncSession, runs: Any) -> None:
    await snapshot_metrics(db, "s1")
    with patch.object(measured, "engine_fingerprint", return_value="newer"):
        await snapshot_metrics(db, "s1")
        await snapshot_metrics(db, "s1")

    assert runs.call_count == 2


async def test_coverage_uploaded_later_counts_at_once(db: AsyncSession, runs: Any) -> None:
    before = await snapshot_metrics(db, "s1")
    db.add(CoverageReport(snapshot_id="s1", overall_percent=80.0))
    await db.commit()
    after = await snapshot_metrics(db, "s1")

    assert (before["coverage_percent"], after["coverage_percent"]) == (0.0, 80.0)
    assert runs.call_count == 1


async def test_storing_a_graph_again_measures_again(db: AsyncSession) -> None:
    await snapshot_metrics(db, "s1")
    await persist_graph(db, "s1", _graph("two"))
    await db.commit()

    assert (await snapshot_metrics(db, "s1"))["total_methods"] == 2


async def test_an_unfinished_analysis_is_not_kept(db: AsyncSession, runs: Any) -> None:
    snapshot = await db.get(RepoSnapshot, "s1")
    assert snapshot
    snapshot.status = SnapshotStatus.running
    await db.commit()

    await snapshot_metrics(db, "s1")
    await snapshot_metrics(db, "s1")

    assert runs.call_count == 2


def test_the_fingerprint_follows_the_source(tmp_path: Any) -> None:
    (tmp_path / "rule.py").write_text("LIMIT = 1", encoding="utf-8")
    before = engine_fingerprint(tmp_path)
    engine_fingerprint.cache_clear()
    same = engine_fingerprint(tmp_path)
    engine_fingerprint.cache_clear()
    (tmp_path / "rule.py").write_text("LIMIT = 2", encoding="utf-8")

    assert before == same != engine_fingerprint(tmp_path)


async def _history(db: AsyncSession) -> dict[str, float]:
    rows = await db.execute(select(HealthScoreHistory.snapshot_id, HealthScoreHistory.overall))
    return {snapshot_id: overall for snapshot_id, overall in rows}


async def test_spare_time_scores_what_nobody_opened(db: AsyncSession) -> None:
    assert await _history(db) == {}

    assert await measure_some() is True
    assert await measure_some() is False

    assert set(await _history(db)) == {"s1"}


async def test_an_old_score_is_replaced_when_the_rules_changed(db: AsyncSession) -> None:
    await measure_some()
    await db.execute(update(HealthScoreHistory).values(overall=1.0))
    await db.commit()

    with patch.object(measured, "engine_fingerprint", return_value="newer"):
        assert await measure_some() is True

    assert (await _history(db))["s1"] > 1.0


async def test_a_gate_leaves_the_history_up_to_date(db: AsyncSession) -> None:
    await snapshot_metrics(db, "s1")
    await db.commit()

    assert set(await _history(db)) == {"s1"}


async def test_an_unfinished_analysis_is_not_scored(db: AsyncSession) -> None:
    await db.execute(update(RepoSnapshot).values(status=SnapshotStatus.failed))
    await db.commit()

    assert await measure_some() is False


async def test_a_snapshot_that_cannot_be_measured_is_tried_once(db: AsyncSession) -> None:
    with (
        patch.object(measured, "_cannot_measure", set()),
        patch.object(measured, "run_health_check", side_effect=ValueError) as rules,
    ):
        assert await measure_some() is True
        assert await measure_some() is False

    assert rules.call_count == 1


async def test_the_worker_measures_when_no_analysis_waits(db: AsyncSession) -> None:
    stop = asyncio.Event()
    job = asyncio.create_task(worker.work(stop, idle_seconds=0.05))
    while not await _history(db):
        await db.rollback()
        await asyncio.sleep(0.05)
    stop.set()
    await asyncio.wait_for(job, 10)
