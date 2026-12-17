"""Overloaded methods share a name: asking for it gives the first one, not a server error."""

from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from eidos.engine.graph.models import SymbolKind
from eidos.main import app
from eidos.storage.database import get_db
from eidos.storage.models import Repo, RepoSnapshot, SnapshotStatus, Symbol
from tests.conftest import create_tables, drop_tables, override_get_db, test_sessionmaker

app.dependency_overrides[get_db] = override_get_db


def _overload(line: int) -> Symbol:
    return Symbol(
        snapshot_id="s1",
        kind=SymbolKind("method"),
        name="Add",
        fq_name="Shop.Cart.Add",
        file_path="Cart.cs",
        start_line=line,
        end_line=line + 1,
    )


@pytest_asyncio.fixture
async def client() -> AsyncIterator[AsyncClient]:
    await create_tables()
    async with test_sessionmaker() as db:
        db.add(Repo(id="r1", name="demo", url="https://example.com/demo"))
        db.add(RepoSnapshot(id="s1", repo_id="r1", status=SnapshotStatus.completed))
        await db.flush()
        db.add_all([_overload(20), _overload(5)])
        await db.commit()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    await drop_tables()


@pytest.mark.asyncio
async def test_a_shared_name_gives_the_first_in_the_file(client: AsyncClient) -> None:
    response = await client.get("/repos/r1/snapshots/s1/symbols/Shop.Cart.Add")

    assert response.status_code == 200
    assert response.json()["start_line"] == 5
