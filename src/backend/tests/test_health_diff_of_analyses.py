"""Comparing two analyses shows what the code gained and lost, with nothing uploaded by hand."""

from __future__ import annotations

from unittest.mock import patch

import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from eidos.core import queue
from eidos.core.config import settings
from eidos.main import app
from eidos.storage.database import get_db
from eidos.storage.models import Repo, RepoSnapshot
from tests.conftest import create_tables, drop_tables, override_get_db, test_sessionmaker

app.dependency_overrides[get_db] = override_get_db

CROWDED = "def crowded(a, b, c, d, e, f, g, h, i, j):\n    return a\n"
OTHER = "def another(a, b, c, d, e, f, g, h, i, j):\n    return a\n"


@pytest_asyncio.fixture(autouse=True)
async def setup_db(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "repos_data_dir", str(tmp_path))
    await drop_tables()
    await create_tables()
    async with test_sessionmaker() as db:
        db.add(Repo(id="r1", name="demo", url="https://example.com/x.git"))
        await db.commit()
    yield
    await drop_tables()


async def _analyse(snapshot_id: str, code: str) -> None:
    def checkout(url, branch, dest, sha, token):
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "app.py").write_text(code, encoding="utf-8")
        return "a" * 40

    async with test_sessionmaker() as db:
        db.add(RepoSnapshot(id=snapshot_id, repo_id="r1"))
        await db.commit()
    with patch("eidos.core.tasks.clone_repo", checkout):
        assert await queue.run_next() == snapshot_id


async def _diff(new: str, previous: str) -> dict:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(f"/repos/r1/snapshots/{new}/health/diff/{previous}")
    assert response.status_code == 200
    return response.json()


async def test_a_new_problem_is_reported_and_a_removed_one_counts_as_fixed() -> None:
    await _analyse("old", CROWDED)
    await _analyse("new", OTHER)

    diff = await _diff("new", "old")

    assert {f["symbol_fq_name"] for f in diff["added"]} == {"app.another"}
    assert {f["symbol_fq_name"] for f in diff["fixed"]} == {"app.crowded"}


async def test_moving_code_down_is_not_a_change() -> None:
    await _analyse("old", CROWDED)
    await _analyse("new", "import os\n\n\n" + CROWDED)

    diff = await _diff("new", "old")

    assert (diff["added"], diff["fixed"]) == ([], [])
    assert diff["unchanged_count"] > 0
