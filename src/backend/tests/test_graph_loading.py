"""The server must judge the same graph the analysis produced, not a poorer copy of it."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest

import eidos.engine
from eidos.analysis.loading import load_graph
from eidos.analysis.persistence import persist_graph
from eidos.engine.analyze import analyze_snapshot_files
from eidos.engine.files import scan_files
from eidos.engine.graph.models import EdgeType, SymbolInfo, SymbolKind
from eidos.engine.rules.code_health import HealthConfig, run_health_check
from eidos.storage.database import async_session
from eidos.storage.models import Edge, Symbol
from tests.conftest import add_snapshots, create_tables, drop_tables

SAMPLE = {
    "Orders.cs": """namespace Shop;

/// Takes orders.
public class Orders : Base, IOrders
{
    public void Place(int a, int b, int c, int d, int e, int f)
    {
        if (a > 0) { if (b > 0) { if (c > 0) { Audit.Log(); } } }
    }
}
""",
    "shop/cart.py": '''import json


class Cart:
    """What a customer picked."""

    def total(self, items):
        return json.loads(items)


class Till:
    def loads(self, value):
        return value
''',
}


@pytest.fixture
async def database():
    await drop_tables()
    await create_tables()
    await add_snapshots("s1")
    yield
    await drop_tables()


async def _round_trip(folder: Path):
    graph = analyze_snapshot_files(folder, scan_files(folder))
    async with async_session() as db:
        await persist_graph(db, "s1", graph)
        await db.commit()
        return graph, await load_graph(db, "s1")


def _verdicts(graph):
    report = run_health_check(graph, HealthConfig())
    return sorted((f.rule_id, f.symbol_fq_name, f.severity, f.message) for f in report.findings)


def _modules(graph):
    """Modules that say something: an empty `__init__.py` leaves nothing to store."""
    return sorted(
        (name, module.symbol_count, module.dependencies)
        for name, module in graph.modules.items()
        if module.symbol_count or module.dependencies
    )


def _sample(tmp_path: Path) -> Path:
    for name, source in SAMPLE.items():
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text(source, encoding="utf-8")
    return tmp_path


async def test_every_field_of_a_symbol_survives_the_database(database, tmp_path):
    graph, loaded = await _round_trip(_sample(tmp_path))

    for fq_name, symbol in graph.symbols.items():
        for field in dataclasses.fields(SymbolInfo):
            before, after = (
                getattr(symbol, field.name),
                getattr(loaded.symbols[fq_name], field.name),
            )
            assert after == before, f"{fq_name}.{field.name}"


async def test_a_call_left_open_stays_open(database, tmp_path):
    graph, loaded = await _round_trip(_sample(tmp_path))

    assert sorted(e.target_fq_name for e in loaded.edges) == sorted(
        e.target_fq_name for e in graph.edges
    )


@pytest.mark.parametrize("corpus", ["sample", "engine"])
async def test_the_server_finds_what_the_command_line_finds(database, tmp_path, corpus):
    engine = Path(eidos.engine.__file__).parent
    graph, loaded = await _round_trip(_sample(tmp_path) if corpus == "sample" else engine)

    assert _verdicts(loaded) == _verdicts(graph)
    assert _modules(loaded) == _modules(graph)


async def test_a_row_of_an_unknown_kind_does_not_break_the_reading(database):
    async with async_session() as db:
        db.add(
            Symbol(
                snapshot_id="s1",
                kind="function",
                name="run",
                fq_name="m.run",
                file_path="m.py",
                start_line=1,
                end_line=2,
            )
        )
        db.add(Edge(snapshot_id="s1", source_fq_name="m.run", target_fq_name="x", edge_type="odd"))
        await db.commit()

        graph = await load_graph(db, "s1")

    assert graph.symbols["m.run"].kind == SymbolKind.METHOD
    assert graph.edges[0].edge_type == EdgeType.USES
