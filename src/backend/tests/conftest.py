"""
Shared test database configuration.

Provides a single in-memory SQLite engine and session factory
used by all API tests. Ensures consistent DB state across test modules.
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from eidos.core.config import settings
from eidos.storage.models import Base

# ---- Global test defaults ------------------------------------------------
# The .env may set EIDOS_AUTH_ENABLED=true for local development.
# Tests expect auth to be *off* by default (anonymous mode); individual test
# files that need auth enable it via a local fixture or mock.
settings.auth_enabled = False

TEST_DB_URL = "sqlite+aiosqlite://"

test_engine = create_async_engine(TEST_DB_URL, echo=False)
test_sessionmaker = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)


async def override_get_db():
    async with test_sessionmaker() as session:
        yield session


async def create_tables():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_tables():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def db_session():
    """Provide a clean async DB session per test (fresh tables)."""
    engine = create_async_engine("sqlite+aiosqlite://", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()
