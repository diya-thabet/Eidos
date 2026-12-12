"""Where the tests keep their data, and how they create it.

Tests read their own variable, never `EIDOS_DATABASE_URL`, and refuse a database whose name lacks
`test`: they empty it.
"""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
from pathlib import Path

import asyncpg
from sqlalchemy.engine import URL, make_url

# Matches `deploy/docker-compose.test.yml`.
DEFAULT_URL = "postgresql+asyncpg://eidos:eidos@127.0.0.1:55432/eidos_test"


def database_url(suffix: str = "") -> str:
    """The test database URL, with `suffix` added to the database name.

    Parallel test workers each get their own database.
    """
    url = make_url(os.environ.get("EIDOS_TEST_DATABASE_URL", DEFAULT_URL))
    if "test" not in (url.database or ""):
        raise RuntimeError(
            f"refusing to use database {url.database!r}: the name must contain 'test'"
        )
    worker = os.environ.get("PYTEST_XDIST_WORKER", "")
    name = "_".join(part for part in (url.database, worker, suffix) if part)
    return url.set(database=name).render_as_string(hide_password=False)


async def _recreate(url: URL) -> None:
    connection = await asyncpg.connect(
        host=url.host, port=url.port, user=url.username, password=url.password, database="postgres"
    )
    try:
        await connection.execute(f'DROP DATABASE IF EXISTS "{url.database}" WITH (FORCE)')
        await connection.execute(f'CREATE DATABASE "{url.database}"')
    finally:
        await connection.close()


def alembic(url: str, *arguments: str) -> None:
    """Run an alembic command against `url`, as a deployment would."""
    result = subprocess.run(
        [sys.executable, "-m", "alembic", *arguments],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "EIDOS_DATABASE_URL": url},
        capture_output=True,
        text=True,
    )
    if result.returncode:
        raise AssertionError(result.stderr[-3000:])


def recreate(url: str) -> None:
    """Drop and create the database behind `url`. Fails loudly if PostgreSQL is not there."""
    target = make_url(url)
    try:
        asyncio.run(_recreate(target))
    except OSError as error:
        raise RuntimeError(
            f"PostgreSQL is not reachable at {target.host}:{target.port}. "
            "Start it with: docker compose -f deploy/docker-compose.test.yml up -d"
        ) from error
