"""A snapshot has one health score, wherever it is shown."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from eidos.analysis.persistence import persist_graph
from eidos.engine.analyze import analyze_snapshot_files
from eidos.engine.files import scan_files
from eidos.engine.rules.code_health import HealthConfig, run_health_check
from eidos.main import app
from eidos.storage.database import async_session
from eidos.storage.models import CoverageReport, RepoSnapshot, SnapshotStatus
from tests.conftest import add_snapshots, create_tables, drop_tables

SNAPSHOT = "/repos/test-repo/snapshots/s1"
SOURCE = "class Till:\n    def A(self, a, b, c, d, e, f, g):\n        return a\n"


@pytest.fixture
async def client(tmp_path):
    await drop_tables()
    await create_tables()
    await add_snapshots("s1")
    (tmp_path / "till.py").write_text(SOURCE, encoding="utf-8")
    async with async_session() as db:
        await persist_graph(db, "s1", analyze_snapshot_files(tmp_path, scan_files(tmp_path)))
        (await db.get(RepoSnapshot, "s1")).status = SnapshotStatus.completed
        await db.commit()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    await drop_tables()


async def _cover(percent: float) -> None:
    async with async_session() as db:
        db.add(CoverageReport(snapshot_id="s1", overall_percent=percent))
        await db.commit()


async def _scores(client, **filters) -> tuple[float, float]:
    report = await client.post(f"{SNAPSHOT}/health", json=filters)
    score = await client.get(f"{SNAPSHOT}/health-score")
    return report.json()["overall_score"], score.json()["overall"]


async def test_the_report_and_the_overview_agree(client):
    report, overview = await _scores(client)

    assert report == overview


async def test_coverage_uploaded_later_reaches_both(client):
    _, before = await _scores(client)
    await _cover(80)

    report, overview = await _scores(client)

    assert report == overview > before


async def test_asking_for_some_findings_does_not_change_the_score(client):
    everything, _ = await _scores(client)

    filtered, _ = await _scores(client, categories=["security"], max_parameters=50)

    assert filtered == everything


def test_the_engine_gives_the_same_score_with_filtered_findings(tmp_path):
    (tmp_path / "till.py").write_text(SOURCE, encoding="utf-8")
    graph = analyze_snapshot_files(tmp_path, scan_files(tmp_path))

    filtered = run_health_check(graph, HealthConfig(categories=["security"]))

    assert filtered.overall_score == run_health_check(graph).overall_score < 100
