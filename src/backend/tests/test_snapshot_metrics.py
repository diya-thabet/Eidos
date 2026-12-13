"""Scores and gates must count what was found, not assume there was nothing."""

from __future__ import annotations

import pytest

from eidos.analysis.metrics import snapshot_metrics
from eidos.analysis.persistence import persist_graph
from eidos.engine.analyze import analyze_snapshot_files
from eidos.engine.files import scan_files
from eidos.storage.database import async_session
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
    assert metrics["findings_by_rule"]["DEP001"] == 1
    assert metrics["dependency_issues"] >= 1
