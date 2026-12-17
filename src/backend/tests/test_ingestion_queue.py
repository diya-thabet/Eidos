"""Analyses wait in the database, one worker runs each, and a restart loses none."""

from __future__ import annotations

import asyncio
from unittest.mock import patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from eidos.core import queue
from eidos.core.config import settings
from eidos.main import app
from eidos.storage.database import get_db
from eidos.storage.models import File, Repo, RepoSnapshot, SnapshotStatus, Symbol
from tests.conftest import create_tables, drop_tables, override_get_db, test_sessionmaker

app.dependency_overrides[get_db] = override_get_db


@pytest_asyncio.fixture(autouse=True)
async def setup_db(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "repos_data_dir", str(tmp_path))  # the default is /data
    await drop_tables()
    await create_tables()
    async with test_sessionmaker() as db:
        db.add(Repo(id="r1", name="demo", url="https://example.com/x.git"))
        await db.commit()
    yield
    await drop_tables()


async def _add(snapshot_id: str, **values) -> None:
    async with test_sessionmaker() as db:
        db.add(RepoSnapshot(id=snapshot_id, repo_id="r1", **values))
        await db.commit()


async def _get(snapshot_id: str) -> RepoSnapshot:
    async with test_sessionmaker() as db:
        snapshot = await db.get(RepoSnapshot, snapshot_id)
        assert snapshot is not None
        return snapshot


async def _count(model) -> int:
    async with test_sessionmaker() as db:
        return int(await db.scalar(select(func.count()).select_from(model)) or 0)


def _checkout(url, branch, dest, sha, token):
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "app.py").write_text("def greet():\n    return 'hi'\n", encoding="utf-8")
    return "a" * 40


async def test_the_api_only_queues_the_analysis() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        with patch("eidos.core.tasks.clone_repo") as clone:
            response = await client.post("/repos/r1/ingest")

    assert response.status_code == 202
    assert (await _get(response.json()["snapshot_id"])).status == SnapshotStatus.pending
    clone.assert_not_called()


async def test_a_worker_analyses_the_oldest_waiting_snapshot() -> None:
    await _add("s1")
    await _add("s2")

    with patch("eidos.core.tasks.clone_repo", _checkout):
        assert await queue.run_next() == "s1"

    assert (await _get("s1")).status == SnapshotStatus.completed
    assert (await _get("s2")).status == SnapshotStatus.pending


async def test_nothing_waiting_means_nothing_to_do() -> None:
    await _add("done", status=SnapshotStatus.completed)
    await _add("broken", status=SnapshotStatus.failed)

    assert await queue.run_next() is None


async def test_two_workers_never_take_the_same_analysis() -> None:
    await _add("s1")
    await _add("s2")
    started: list[str] = []
    both = asyncio.Event()

    async def slow(snapshot_id: str) -> None:
        started.append(snapshot_id)
        if len(started) == 2:
            both.set()
        await asyncio.wait_for(both.wait(), 10)

    taken = await asyncio.gather(queue.run_next(slow), queue.run_next(slow))

    assert sorted(taken) == ["s1", "s2"]


async def test_an_analysis_whose_worker_died_is_done_again_from_clean() -> None:
    await _add("s1")
    with patch("eidos.core.tasks.clone_repo", _checkout):
        await queue.run_next()
    files, symbols = await _count(File), await _count(Symbol)
    async with test_sessionmaker() as db:  # as a killed worker leaves it
        snapshot = await db.get(RepoSnapshot, "s1")
        snapshot.status = SnapshotStatus.running
        await db.commit()

    with patch("eidos.core.tasks.clone_repo", _checkout):
        assert await queue.run_next() == "s1"

    assert (await _get("s1")).status == SnapshotStatus.completed
    assert (await _count(File), await _count(Symbol)) == (files, symbols)


async def test_an_analysis_that_keeps_killing_its_worker_is_given_up() -> None:
    await _add("s1", status=SnapshotStatus.running, attempts=queue.MAX_ATTEMPTS)
    await _add("s2")

    async def nothing(snapshot_id: str) -> None:
        return None

    assert await queue.run_next(nothing) == "s2"
    given_up = await _get("s1")
    assert given_up.status == SnapshotStatus.failed
    assert "3 times" in (given_up.error_message or "")


async def test_stopping_the_worker_puts_its_analysis_back_without_counting_it() -> None:
    await _add("s1")
    started = asyncio.Event()

    async def forever(snapshot_id: str) -> None:
        started.set()
        await asyncio.sleep(60)

    job = asyncio.create_task(queue.run_next(forever))
    await asyncio.wait_for(started.wait(), 10)
    job.cancel()
    with pytest.raises(asyncio.CancelledError):
        await job

    snapshot = await _get("s1")
    assert (snapshot.status, snapshot.attempts) == (SnapshotStatus.pending, 0)


async def test_the_worker_loop_runs_what_is_waiting_and_stops_when_asked() -> None:
    from eidos import worker

    await _add("s1")
    stop = asyncio.Event()

    async def finish(snapshot_id: str) -> None:
        async with test_sessionmaker() as db:
            snapshot = await db.get(RepoSnapshot, snapshot_id)
            snapshot.status = SnapshotStatus.completed
            await db.commit()
        stop.set()

    await asyncio.wait_for(worker.work(stop, finish, idle_seconds=0.05), 10)

    assert (await _get("s1")).status == SnapshotStatus.completed
