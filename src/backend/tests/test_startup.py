"""The server starts only on a migrated PostgreSQL, and says what to do otherwise."""

from __future__ import annotations

import logging
from unittest.mock import AsyncMock, patch

import pytest
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from eidos.core.config import Settings
from eidos.main import app, lifespan
from eidos.storage.schema import SchemaNotReady, check_schema
from tests import postgres


async def _check(url: str) -> None:
    engine = create_async_engine(url, poolclass=NullPool)
    try:
        await check_schema(engine)
    finally:
        await engine.dispose()


@pytest.fixture(scope="module")
def schema_database() -> str:
    url = postgres.database_url("schema")
    postgres.recreate(url)
    return url


async def test_an_empty_database_is_refused_with_the_command_to_run(schema_database):
    with pytest.raises(SchemaNotReady, match="alembic upgrade head"):
        await _check(schema_database)


def test_a_migrated_database_is_accepted(schema_database):
    import asyncio

    postgres.alembic(schema_database, "upgrade", "head")

    asyncio.run(_check(schema_database))


async def test_an_unreachable_database_is_refused():
    with pytest.raises(SchemaNotReady, match="cannot reach"):
        await _check("postgresql+asyncpg://eidos:eidos@127.0.0.1:1/eidos_test")


async def test_the_server_does_not_start_when_the_check_fails():
    failing = AsyncMock(side_effect=SchemaNotReady("not migrated"))
    with patch("eidos.main.check_schema", failing), pytest.raises(SchemaNotReady):
        async with lifespan(app):
            pass


def test_another_database_is_refused_by_the_settings():
    with pytest.raises(ValidationError, match="PostgreSQL"):
        Settings(database_url="sqlite+aiosqlite:///eidos.db")


@pytest.mark.parametrize("name", ["EIDOS_IN_MEMORY_DB", "EIDOS_DEMO_MODE"])
def test_a_removed_setting_is_warned_about_not_fatal(name, monkeypatch, caplog):
    monkeypatch.setenv(name, "true")

    with caplog.at_level(logging.WARNING, logger="eidos.core.config"):
        Settings()

    assert name in caplog.text
