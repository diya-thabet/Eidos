"""
Deleting a repository or a snapshot is one statement: the database removes what belongs to it.

Loading the children to delete them one by one took half a minute for a small repository.
"""

from collections.abc import AsyncIterator, Iterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, func, select
from sqlalchemy.engine import Engine

from eidos.engine.graph.models import SymbolKind
from eidos.main import app
from eidos.storage.database import get_db
from eidos.storage.models import File, Repo, RepoSnapshot, Symbol
from tests.conftest import create_tables, drop_tables, override_get_db, test_sessionmaker

app.dependency_overrides[get_db] = override_get_db


@pytest_asyncio.fixture
async def client() -> AsyncIterator[AsyncClient]:
    await create_tables()
    await _seed()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    await drop_tables()


async def _seed() -> None:
    async with test_sessionmaker() as db:
        db.add(Repo(id="r1", name="demo", url="https://example.com/demo"))
        db.add(RepoSnapshot(id="s1", repo_id="r1"))
        await db.flush()
        files = [
            File(snapshot_id="s1", path=f"f{n}.py", language="python", hash="h", size_bytes=1)
            for n in range(3)
        ]
        db.add_all(files)
        await db.flush()
        db.add(
            Symbol(
                snapshot_id="s1",
                file_id=files[0].id,
                kind=SymbolKind("method"),
                name="a",
                fq_name="m.a",
                file_path="f0.py",
                start_line=1,
                end_line=2,
            )
        )
        await db.commit()


@pytest.fixture
def deletes() -> Iterator[list[str]]:
    seen: list[str] = []

    def note(conn, cursor, statement, parameters, context, executemany) -> None:  # type: ignore[no-untyped-def]
        if statement.startswith("DELETE"):
            seen.append(statement.split()[2])

    event.listen(Engine, "before_cursor_execute", note)
    yield seen
    event.remove(Engine, "before_cursor_execute", note)


async def _left_of_the_snapshot() -> list[int]:
    """Only the seeded snapshot's rows: other tests may leave their own behind."""
    queries = [
        select(func.count()).where(RepoSnapshot.id == "s1"),
        select(func.count()).where(File.snapshot_id == "s1"),
        select(func.count()).where(Symbol.snapshot_id == "s1"),
    ]
    async with test_sessionmaker() as db:
        return [int(await db.scalar(query) or 0) for query in queries]


@pytest.mark.parametrize(
    ("address", "table"),
    [("/repos/r1/snapshots/s1", "repo_snapshots"), ("/repos/r1", "repos")],
)
@pytest.mark.asyncio
async def test_one_statement_removes_everything(client, deletes, address, table) -> None:
    response = await client.delete(address)

    assert response.status_code == 204
    assert deletes == [table]
    assert await _left_of_the_snapshot() == [0, 0, 0]
