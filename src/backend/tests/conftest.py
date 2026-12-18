"""
Shared test database configuration.

Tests run on PostgreSQL, the database Eidos runs on. Each test process has its own database:
the schema is created once and emptied between tests. See `tests/postgres.py` for where it lives.
"""

import asyncio
import os

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from tests import postgres

TEST_DB_URL = postgres.database_url()

# Set before eidos is imported, so the application itself can only reach the test database.
os.environ["EIDOS_DATABASE_URL"] = TEST_DB_URL
os.environ["EIDOS_IN_MEMORY_DB"] = "false"
os.environ["EIDOS_DEMO_MODE"] = "false"

from eidos.core.config import settings  # noqa: E402
from eidos.storage import database  # noqa: E402
from eidos.storage.models import Base, Repo, RepoSnapshot  # noqa: E402

# ---- Global test defaults ------------------------------------------------
# The .env may set EIDOS_AUTH_ENABLED=true for local development.
# Tests expect auth to be *off* by default (anonymous mode); individual test
# files that need auth enable it via a local fixture or mock.
settings.auth_enabled = False

# No pooling: every test has its own event loop, and a connection cannot move between loops.
# A lock that cannot be had fails the test; without a limit a leaked session hangs the whole run.
test_engine = create_async_engine(
    TEST_DB_URL,
    poolclass=NullPool,
    connect_args={"server_settings": {"lock_timeout": "15s"}},
)
test_sessionmaker = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

# Code that opens its own session, such as background tasks, must use the same database.
database.engine = test_engine
database.async_session.configure(bind=test_engine)

_TABLES = ", ".join(f'"{table.name}"' for table in Base.metadata.sorted_tables)


async def override_get_db():
    async with test_sessionmaker() as session:
        yield session


async def create_tables():
    """Make sure the tables exist. They normally do: the schema is created once per process."""
    async with test_engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)


async def drop_tables():
    """Empty every table. Dropping and recreating them for each test would be far slower."""
    async with test_engine.begin() as conn:
        await conn.execute(text(f"TRUNCATE {_TABLES} RESTART IDENTITY CASCADE"))


postgres.recreate(TEST_DB_URL)
asyncio.run(create_tables())


async def add_snapshots(*snapshot_ids: str) -> None:
    """A repository with these snapshots: the database refuses data that belongs to none."""
    async with test_sessionmaker() as db:
        db.add(Repo(id="test-repo", name="test", url="https://example.com/test"))
        db.add_all(RepoSnapshot(id=i, repo_id="test-repo") for i in snapshot_ids)
        await db.commit()


@pytest.fixture
async def db_session():
    """Provide a clean async DB session per test."""
    await drop_tables()
    async with test_sessionmaker() as session:
        yield session
    await drop_tables()
