"""Runs the queued analyses: `python -m eidos.worker`. Start as many as there is room for."""

from __future__ import annotations

import asyncio
import logging
import signal
from contextlib import suppress

from eidos.core import queue
from eidos.core.config import settings
from eidos.core.logs import configure_logging
from eidos.core.tasks import run_ingestion
from eidos.storage.database import engine
from eidos.storage.schema import check_schema

logger = logging.getLogger(__name__)


async def work(
    stop: asyncio.Event, process: queue.Process = run_ingestion, idle_seconds: float = 2.0
) -> None:
    """Takes one job after another until `stop` is set."""
    while not stop.is_set():
        try:
            if await queue.run_next(process):
                continue
        except Exception:
            # the database being away must not end the worker
            logger.exception("Could not take the next job")
        with suppress(TimeoutError):
            await asyncio.wait_for(stop.wait(), idle_seconds)


async def serve() -> None:
    """Works until the process is told to stop, then puts an unfinished job back."""
    await check_schema(engine)
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    job = asyncio.create_task(work(stop))

    def _stop(*_: object) -> None:
        stop.set()
        loop.call_soon_threadsafe(job.cancel)

    for name in (signal.SIGINT, signal.SIGTERM):
        signal.signal(name, _stop)
    logger.info("Worker started")
    with suppress(asyncio.CancelledError):
        await job
    await engine.dispose()
    logger.info("Worker stopped")


if __name__ == "__main__":
    configure_logging(settings.edition)
    asyncio.run(serve())
