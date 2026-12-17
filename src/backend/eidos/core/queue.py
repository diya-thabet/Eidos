"""
The analyses waiting to run. A snapshot that is `pending` or `running` is a job.

A worker holds a PostgreSQL advisory lock on its job for as long as it works. The database drops the
lock when the worker's connection ends, so a `running` snapshot nobody holds was left by a worker
that died, and the next one does it again. No timeouts and no heartbeats.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable

from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from eidos.core.retention import cleanup_clone
from eidos.core.tasks import run_ingestion
from eidos.storage import database
from eidos.storage.models import (
    Dependency,
    Edge,
    File,
    HealthFindingPersisted,
    RepoSnapshot,
    SnapshotStatus,
    Summary,
    Symbol,
)

logger = logging.getLogger(__name__)

# an analysis that has taken its worker down this many times is given up
MAX_ATTEMPTS = 3

_WAITING = (SnapshotStatus.pending, SnapshotStatus.running)
_LOCK = text("SELECT pg_try_advisory_lock(hashtextextended(:job, 0))")
_UNLOCK = text("SELECT pg_advisory_unlock(hashtextextended(:job, 0))")
# what an analysis writes, children first
_OUTPUT = (Edge, Summary, Dependency, HealthFindingPersisted, Symbol, File)

Process = Callable[[str], Awaitable[None]]


async def run_next(process: Process = run_ingestion) -> str | None:
    """Runs the oldest analysis nobody else is running; returns its snapshot id, if any."""
    async with database.engine.connect() as holder:
        # no transaction is left open on this connection while the job runs
        await holder.execution_options(isolation_level="AUTOCOMMIT")
        for snapshot_id in await _waiting():
            if not await holder.scalar(_LOCK, {"job": snapshot_id}):
                continue
            try:
                if await _claim(snapshot_id):
                    await _run(snapshot_id, process)
                    return snapshot_id
            finally:
                await _unlock(holder, snapshot_id)
    return None


async def _waiting() -> list[str]:
    async with database.async_session() as db:
        query = (
            select(RepoSnapshot.id)
            .where(RepoSnapshot.status.in_(_WAITING))
            .order_by(RepoSnapshot.created_at, RepoSnapshot.id)
        )
        return list(await db.scalars(query))


async def _claim(snapshot_id: str) -> bool:
    """With the lock held: counts the attempt and clears what an earlier one left behind."""
    async with database.async_session() as db:
        snapshot = await db.get(RepoSnapshot, snapshot_id)
        # another worker may have finished it between the listing and the lock
        if snapshot is None or snapshot.status not in _WAITING:
            return False
        if snapshot.attempts >= MAX_ATTEMPTS:
            _give_up(snapshot)
            await db.commit()
            return False
        if snapshot.attempts or snapshot.status == SnapshotStatus.running:
            await _start_over(db, snapshot)
        snapshot.attempts += 1
        await db.commit()
        return True


def _give_up(snapshot: RepoSnapshot) -> None:
    message = f"Stopped {snapshot.attempts} times before finishing; not tried again"
    logger.error("Snapshot %s: %s", snapshot.id, message)
    snapshot.status = SnapshotStatus.failed
    snapshot.error_message = message
    snapshot.progress_message = message


async def _start_over(db: AsyncSession, snapshot: RepoSnapshot) -> None:
    logger.warning("Snapshot %s was left unfinished; starting it again", snapshot.id)
    for model in _OUTPUT:
        await db.execute(delete(model).where(model.snapshot_id == snapshot.id))
    await asyncio.to_thread(cleanup_clone, snapshot.repo_id, snapshot.id)
    snapshot.status = SnapshotStatus.pending
    snapshot.progress_percent = 0


async def _run(snapshot_id: str, process: Process) -> None:
    try:
        await process(snapshot_id)
    except asyncio.CancelledError:
        # asked to stop: the job goes back, and this attempt does not count against it
        await _put_back(snapshot_id)
        raise


async def _put_back(snapshot_id: str) -> None:
    async with database.async_session() as db:
        snapshot = await db.get(RepoSnapshot, snapshot_id)
        if snapshot is not None and snapshot.status in _WAITING:
            await _start_over(db, snapshot)
            snapshot.attempts = max(snapshot.attempts - 1, 0)
            await db.commit()


async def _unlock(holder: AsyncConnection, snapshot_id: str) -> None:
    try:
        await holder.execute(_UNLOCK, {"job": snapshot_id})
    except Exception:
        # closing the connection releases the lock too
        logger.warning("Could not release the lock on %s", snapshot_id, exc_info=True)
        await holder.invalidate()
