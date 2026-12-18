"""The search by meaning endpoint: honest about whether it can answer yet."""

from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from eidos.api import meaning
from eidos.core.config import settings
from eidos.main import app
from eidos.semantic import service
from eidos.storage.database import get_db
from tests.conftest import (
    add_snapshots,
    create_tables,
    drop_tables,
    override_get_db,
    test_sessionmaker,
)
from tests.fake_embedder import FakeEmbedder
from tests.test_semantic import _symbols

app.dependency_overrides[get_db] = override_get_db
URL = "/repos/test-repo/snapshots/s1/search/meaning"


@pytest_asyncio.fixture(autouse=True)
async def database():
    await drop_tables()
    await create_tables()
    await add_snapshots("s1")
    await _symbols(
        "s1",
        ("a.dispatch", "put the job in the waiting line"),
        ("a.charge", "take the payment"),
        ("a.notify", "send an email"),
    )
    yield
    await drop_tables()


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


@pytest.fixture
def on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "semantic_search", True)
    monkeypatch.setattr(settings, "semantic_model", "fake-1")
    monkeypatch.setattr(meaning, "get_embedder", lambda: FakeEmbedder())


async def _embed() -> None:
    async with test_sessionmaker() as db:
        while await service.embed_step(db, FakeEmbedder()):
            pass


async def test_with_the_search_off_it_says_so_and_finds_nothing(client: AsyncClient) -> None:
    body = (await client.get(URL, params={"q": "queue"})).json()

    assert (body["state"], body["hits"]) == ("unavailable", [])


async def test_while_vectors_are_made_it_says_how_far_and_finds_nothing(
    client: AsyncClient, on: None
) -> None:
    async with test_sessionmaker() as db:
        await service.embed_step(db, FakeEmbedder(), 2)

    body = (await client.get(URL, params={"q": "queue"})).json()

    assert (body["state"], body["done"], body["total"], body["hits"]) == ("preparing", 2, 3, [])


async def test_when_ready_it_answers_by_meaning(client: AsyncClient, on: None) -> None:
    await _embed()

    body = (await client.get(URL, params={"q": "what is waiting to run?"})).json()

    assert body["state"] == "ready"
    assert body["hits"][0]["entity_id"] == "a.dispatch"
    assert body["hits"][0]["file_path"] == "a/dispatch.py"


async def test_a_symbol_named_like_the_question_comes_first(client: AsyncClient, on: None) -> None:
    await _embed()

    body = (await client.get(URL, params={"q": "notify"})).json()

    assert body["hits"][0]["entity_id"] == "a.notify"


async def test_the_number_of_results_is_limited(client: AsyncClient, on: None) -> None:
    await _embed()

    body = (await client.get(URL, params={"q": "waiting", "limit": 1})).json()

    assert len(body["hits"]) == 1


async def test_a_model_that_cannot_load_here_is_unavailable(
    client: AsyncClient, on: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _embed()
    monkeypatch.setattr(meaning, "get_embedder", lambda: None)

    assert (await client.get(URL, params={"q": "queue"})).json()["state"] == "unavailable"


async def test_an_unknown_snapshot_is_not_found(client: AsyncClient, on: None) -> None:
    response = await client.get(
        "/repos/test-repo/snapshots/nope/search/meaning", params={"q": "queue"}
    )

    assert response.status_code == 404
