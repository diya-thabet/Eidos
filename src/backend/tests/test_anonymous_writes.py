"""With sign-in off, what is saved in the built-in user's name must still satisfy the database."""

from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from eidos.core.config import settings
from eidos.main import app
from eidos.storage.database import get_db
from eidos.storage.models import User, UserRole
from tests.conftest import drop_tables, override_get_db, test_sessionmaker

app.dependency_overrides[get_db] = override_get_db


@pytest_asyncio.fixture(autouse=True)
async def empty_database():
    await drop_tables()
    yield
    await drop_tables()


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
async def test_an_api_key_can_be_created(client):
    response = await client.post("/auth/api-keys", params={"name": "ci"})

    assert response.status_code == 201, response.text


@pytest.mark.asyncio
async def test_a_team_can_be_created(client):
    response = await client.post("/teams", json={"name": "core"})

    assert response.status_code == 201, response.text


@pytest.mark.asyncio
async def test_the_stored_user_has_no_special_rights(client):
    await client.post("/auth/api-keys", params={"name": "ci"})

    async with test_sessionmaker() as db:
        stored = await db.get(User, "anonymous")
    assert stored is not None
    assert stored.role == UserRole.user


@pytest.mark.asyncio
async def test_its_key_stops_working_once_sign_in_is_on(client, monkeypatch):
    key = (await client.post("/auth/api-keys", params={"name": "ci"})).json()["key"]
    monkeypatch.setattr(settings, "auth_enabled", True)

    response = await client.get("/auth/me", headers={"X-API-Key": key})

    assert response.status_code == 401
