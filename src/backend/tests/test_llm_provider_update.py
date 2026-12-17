"""
Changing a provider.

A stored key belongs to the address it was entered for: moving the address without a new key used to
send the old key to the new server.
"""

from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from eidos.main import app
from eidos.storage.database import get_db

from .conftest import create_tables, drop_tables, override_get_db

pytestmark = pytest.mark.asyncio

FIRST = "http://first.test/v1"


@pytest_asyncio.fixture
async def client(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[AsyncClient]:
    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)
    await drop_tables()
    await create_tables()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


async def _changed(client: AsyncClient, change: dict[str, str]) -> tuple[int, dict[str, object]]:
    body = {"name": "p", "base_url": FIRST, "api_key": "fake-key"}
    created = (await client.post("/admin/llm-providers", json=body)).json()
    url = f"/admin/llm-providers/{created['id']}"
    response = await client.patch(url, json=change)
    return response.status_code, (await client.get(url)).json()


@pytest.mark.parametrize(
    "change", [{"name": "q"}, {"base_url": FIRST + "/"}, {"default_model": "m"}]
)
async def test_the_key_stays_while_the_address_does(client, change):
    assert (await _changed(client, change))[1]["has_api_key"] is True


async def test_a_new_address_drops_the_old_key(client):
    status, provider = await _changed(client, {"base_url": "http://second.test/v1"})

    assert (status, provider["has_api_key"]) == (200, False)


async def test_a_new_address_with_its_key_keeps_it(client):
    change = {"base_url": "http://second.test/v1", "api_key": "fake-key-2"}

    assert (await _changed(client, change))[1]["has_api_key"] is True


@pytest.mark.parametrize("change", [{"name": "  "}, {"base_url": ""}])
async def test_name_and_address_cannot_be_emptied(client, change):
    status, provider = await _changed(client, change)

    assert (status, provider["name"], provider["base_url"]) == (400, "p", FIRST)
