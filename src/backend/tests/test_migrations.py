"""The migrations must build, on an empty PostgreSQL, exactly the schema the models describe."""

from __future__ import annotations

import asyncio
from typing import Any

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy.ext.asyncio import create_async_engine

from eidos.storage.models import Base
from tests import postgres


@pytest.fixture(scope="module")
def empty_database() -> str:
    url = postgres.database_url("migrations")
    postgres.recreate(url)
    return url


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
    postgres.alembic(empty_database, "upgrade", "head")

    assert _differences(empty_database) == []


def test_the_migrations_can_be_undone_and_applied_again(empty_database: str) -> None:
    postgres.alembic(empty_database, "upgrade", "head")
    postgres.alembic(empty_database, "downgrade", "base")
    postgres.alembic(empty_database, "upgrade", "head")

    assert _differences(empty_database) == []
