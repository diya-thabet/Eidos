"""Scores and gates must count what was found, not assume there was nothing."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from eidos.analysis.loading import load_graph
from eidos.analysis.metrics import snapshot_metrics
from eidos.analysis.persistence import persist_graph
from eidos.api.portable import _export_symbols, _import_symbols
from eidos.engine.analyze import analyze_snapshot_files
from eidos.engine.files import scan_files
from eidos.main import app
from eidos.storage.database import async_session
from eidos.storage.models import HealthScoreHistory, RepoSnapshot, SnapshotStatus
from tests.conftest import add_snapshots, create_tables, drop_tables

BRANCHES = "".join(f"        if value == {n}:\n            return {n}\n" for n in range(35))
SOURCE = f"""class Settings:
    def pick(self, value):
{BRANCHES}        return 0
"""


@pytest.fixture
async def metrics(tmp_path):
    await drop_tables()
    await create_tables()
    await add_snapshots("s1")
    (tmp_path / "settings.py").write_text(SOURCE, encoding="utf-8")
    (tmp_path / "requirements.txt").write_text("requests\n", encoding="utf-8")
    graph = analyze_snapshot_files(tmp_path, scan_files(tmp_path))
    async with async_session() as db:
        await persist_graph(db, "s1", graph)
        await db.commit()
        yield await snapshot_metrics(db, "s1")
    await drop_tables()


async def test_errors_are_counted(metrics):
    assert metrics["error_count"] >= 1
    assert metrics["findings_by_rule"]["CX005"] == 1
    assert metrics["total_findings"] >= metrics["error_count"] + metrics["warning_count"]


async def test_dependency_findings_survive_the_database(metrics):
    assert metrics["total_dependencies"] == 1
    assert metrics["findings_by_rule"]["DEP001"] == 1
    assert metrics["dependency_issues"] >= 1


@pytest.mark.parametrize("status", [SnapshotStatus.pending, SnapshotStatus.running])
async def test_an_unfinished_analysis_has_no_score(status):
    await drop_tables()
    await create_tables()
    await add_snapshots("s1")
    async with async_session() as db:
        (await db.get(RepoSnapshot, "s1")).status = status
        await db.commit()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        overview = await client.get("/repos/test-repo/snapshots/s1/health-score")
        report = await client.post("/repos/test-repo/snapshots/s1/health", json={})

    assert (overview.status_code, report.status_code) == (409, 409)
    async with async_session() as db:
        assert (await db.execute(select(HealthScoreHistory))).first() is None
    await drop_tables()


async def test_an_exported_analysis_keeps_its_measurements(tmp_path):
    await drop_tables()
    await create_tables()
    await add_snapshots("s1", "s2")
    (tmp_path / "settings.py").write_text(SOURCE, encoding="utf-8")
    graph = analyze_snapshot_files(tmp_path, scan_files(tmp_path))
    async with async_session() as db:
        await persist_graph(db, "s1", graph)
        await db.commit()

        _import_symbols(db, "s2", await _export_symbols(db, "s1"))
        await db.commit()

        copy = await load_graph(db, "s2")

    assert copy.symbols == graph.symbols
    await drop_tables()
