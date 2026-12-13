"""What real source code contains must be storable: long C++ types, odd bytes."""

from __future__ import annotations

from sqlalchemy import select

from eidos.analysis.persistence import persist_graph
from eidos.engine.analyze import analyze_snapshot_files
from eidos.storage.models import Symbol
from tests.conftest import add_snapshots, drop_tables, test_sessionmaker

LONG_TYPE = "std::map<" + "std::basic_string<char>, " * 20 + "int>"


async def _store(tmp_path, name: str, source: bytes, language: str) -> list[Symbol]:
    (tmp_path / name).write_bytes(source)
    graph = analyze_snapshot_files(tmp_path, [{"path": name, "language": language}])
    await drop_tables()
    await add_snapshots("snap-real")
    async with test_sessionmaker() as db:
        await persist_graph(db, "snap-real", graph, tmp_path)
        await db.commit()
        return list((await db.execute(select(Symbol))).scalars())


async def test_a_very_long_return_type_is_stored_whole(tmp_path):
    source = f"{LONG_TYPE} lookup() {{ return {{}}; }}\n".encode()

    symbols = await _store(tmp_path, "a.cpp", source, "cpp")

    stored = next(s for s in symbols if s.name == "lookup")
    assert len(stored.return_type) > 256


async def test_a_null_character_in_a_source_file_does_not_stop_the_analysis(tmp_path):
    source = b'def marker():\n    """before\x00after"""\n    return "x\x00y"\n'

    symbols = await _store(tmp_path, "a.py", source, "python")

    assert any(s.name == "marker" for s in symbols)
