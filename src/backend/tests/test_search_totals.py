"""A page of search results says how many there are in all, and every one can be reached."""

from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from eidos.main import app
from eidos.storage.database import get_db
from eidos.storage.models import Repo, RepoSnapshot, SnapshotStatus, Symbol
from tests.conftest import create_tables, drop_tables, override_get_db, test_sessionmaker

app.dependency_overrides[get_db] = override_get_db

SEARCH = "/repos/r1/snapshots/s1/search"
FULLTEXT = "/repos/r1/snapshots/s1/fulltext"


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    await drop_tables()
    await create_tables()
    async with test_sessionmaker() as db:
        db.add(Repo(id="r1", name="demo", url="https://example.com/x.git"))
        db.add(RepoSnapshot(id="s1", repo_id="r1", status=SnapshotStatus.completed))
        await db.commit()
        names = [f"order_step_{n}" for n in range(12)] + ["order"]  # the best match is stored last
        for line, name in enumerate(names, 1):
            db.add(
                Symbol(
                    snapshot_id="s1",
                    kind="function",
                    name=name,
                    fq_name=f"app.{name}",
                    file_path="app.py",
                    start_line=line,
                    end_line=line,
                    signature="def order()",
                )
            )
        await db.commit()
    yield
    await drop_tables()


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.parametrize("path", [SEARCH, FULLTEXT])
async def test_the_total_counts_every_match_not_the_page(client: AsyncClient, path: str) -> None:
    page = (await client.get(f"{path}?q=order&limit=2")).json()

    assert (page["total"], len(page["items"]), page["has_more"]) == (13, 2, True)


@pytest.mark.parametrize("path", [SEARCH, FULLTEXT])
async def test_the_pages_together_hold_every_match_once(client: AsyncClient, path: str) -> None:
    seen: list[str] = []
    for offset in range(0, 13, 3):
        page = (await client.get(f"{path}?q=order&limit=3&offset={offset}")).json()
        seen += [item["entity_id"] for item in page["items"]]

    assert len(seen) == len(set(seen)) == 13
    assert page["has_more"] is False


async def test_the_best_match_comes_first_however_many_there_are(client: AsyncClient) -> None:
    page = (await client.get(f"{SEARCH}?q=order&limit=1")).json()

    assert page["items"][0]["entity_id"] == "app.order"


async def test_a_percent_sign_is_a_character_and_not_a_wildcard(client: AsyncClient) -> None:
    assert (await client.get(f"{SEARCH}?q=%25")).json()["total"] == 0
