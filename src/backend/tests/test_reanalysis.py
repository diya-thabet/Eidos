"""Analysing a repository again must give the truth about the code as it is now."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from eidos.analysis.loading import load_graph
from eidos.core.tasks import _analyze_phase, _scan_phase
from eidos.storage.database import async_session
from eidos.storage.models import RepoSnapshot, SnapshotStatus
from tests.conftest import add_snapshots, create_tables, drop_tables

CART = '''def total(items):
    """Add them up."""
    result = 0
    for item in items:
        if item:
            result += item
    return result
'''
TILL = "from cart import total\n\n\ndef charge(items):\n    return total(items)\n"


@pytest.fixture
async def database():
    await drop_tables()
    await create_tables()
    await add_snapshots("s1", "s2")
    yield
    await drop_tables()


async def _analyse(folder, snapshot_id):
    async with async_session() as db:
        snapshot = await db.get(RepoSnapshot, snapshot_id)
        entries = await _scan_phase(AsyncMock(), db, snapshot_id, snapshot, folder)
        await _analyze_phase(AsyncMock(), db, snapshot_id, folder, entries)
        snapshot.status = SnapshotStatus.completed
        await db.commit()
        return await load_graph(db, snapshot_id)


async def test_a_second_analysis_keeps_what_the_first_measured(database, tmp_path):
    (tmp_path / "cart.py").write_text(CART, encoding="utf-8")
    first = await _analyse(tmp_path, "s1")

    second = await _analyse(tmp_path, "s2")

    assert second.symbols["cart.total"] == first.symbols["cart.total"]
    assert second.symbols["cart.total"].cyclomatic_complexity == 3


async def test_a_removed_file_leaves_nothing_behind(database, tmp_path):
    (tmp_path / "cart.py").write_text(CART, encoding="utf-8")
    (tmp_path / "till.py").write_text(TILL, encoding="utf-8")
    await _analyse(tmp_path, "s1")
    (tmp_path / "till.py").unlink()

    second = await _analyse(tmp_path, "s2")

    assert sorted(second.symbols) == ["cart.total"]


async def test_a_changed_file_still_reaches_the_unchanged_ones(database, tmp_path):
    (tmp_path / "cart.py").write_text(CART, encoding="utf-8")
    (tmp_path / "till.py").write_text(TILL, encoding="utf-8")
    await _analyse(tmp_path, "s1")
    (tmp_path / "till.py").write_text(TILL + "\n\ndef refund():\n    pass\n", encoding="utf-8")

    second = await _analyse(tmp_path, "s2")

    assert "till.charge" in second.get_callers("cart.total")
