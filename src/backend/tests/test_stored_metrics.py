"""The rules run once per snapshot, and again when they changed or the analysis did."""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from typing import Any
from unittest.mock import patch

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from eidos.analysis import metrics as measured
from eidos.analysis.metrics import engine_fingerprint, snapshot_metrics
from eidos.analysis.persistence import persist_graph
from eidos.engine.graph.graph_builder import CodeGraph
from eidos.engine.graph.models import SymbolInfo, SymbolKind
from eidos.storage.database import async_session
from eidos.storage.models import CoverageReport, RepoSnapshot, SnapshotStatus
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
