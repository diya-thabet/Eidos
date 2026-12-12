"""The migrations must build, on an empty PostgreSQL, exactly the schema the models describe."""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy.ext.asyncio import create_async_engine

from eidos.storage.models import Base
from tests import postgres

BACKEND = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def empty_database() -> str:
    url = postgres.database_url("migrations")
    postgres.recreate(url)
    return url


def _alembic(url: str, *arguments: str) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "alembic", *arguments],
        cwd=BACKEND,
        env={**os.environ, "EIDOS_DATABASE_URL": url},
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr[-3000:]


def _differences(url: str) -> list[Any]:
    async def compare() -> list[Any]:
        engine = create_async_engine(url)
        try:
            async with engine.connect() as connection:
                return await connection.run_sync(
                    lambda sync: compare_metadata(MigrationContext.configure(sync), Base.metadata)
                )
        finally:
            await engine.dispose()

    return asyncio.run(compare())


def test_upgrading_an_empty_database_gives_the_schema_of_the_models(empty_database: str) -> None:
    _alembic(empty_database, "upgrade", "head")

    assert _differences(empty_database) == []


def test_the_migrations_can_be_undone_and_applied_again(empty_database: str) -> None:
    _alembic(empty_database, "upgrade", "head")
    _alembic(empty_database, "downgrade", "base")
    _alembic(empty_database, "upgrade", "head")

    assert _differences(empty_database) == []
