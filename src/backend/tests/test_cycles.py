"""Finding cycles: all of them, the same ones every time, however deep the code is."""

from __future__ import annotations

import pytest

from eidos.engine.graph.call_cycles import detect_call_cycles
from eidos.engine.graph.cycles import cycles_through_all, knots
from eidos.engine.graph.graph_builder import CodeGraph
from eidos.engine.graph.models import EdgeInfo, EdgeType, SymbolInfo, SymbolKind
from eidos.engine.rules.code_health import run_health_check

CYCLE_RULES = {"DS001", "AR001", "MC005"}


def test_things_that_reach_each_other_are_one_knot() -> None:
    uses = {"a": {"b"}, "b": {"c"}, "c": {"a"}, "d": {"a", "e"}, "e": {"d"}, "f": {"a"}}

    assert knots(uses) == [["a", "b", "c"], ["d", "e"]]


def test_a_thing_that_uses_itself_is_not_a_knot() -> None:
    assert knots({"a": {"a"}}) == []


def test_a_very_long_chain_does_not_exhaust_the_stack() -> None:
    size = 20_000
    ring = {str(n): {str((n + 1) % size)} for n in range(size)}

    assert len(knots(ring)[0]) == size


def test_functions_that_call_in_a_very_long_ring_are_found() -> None:
    size = 5_000
    ring = {f"f{n}": [f"f{(n + 1) % size}"] for n in range(size)}

    assert detect_call_cycles(ring).largest_cycle_size == size


def test_every_member_of_a_knot_is_in_a_reported_cycle() -> None:
    uses = {"a": {"b", "c"}, "b": {"a", "c"}, "c": {"a", "b"}}

    assert cycles_through_all(uses) == [["a", "b", "a"], ["a", "c", "a"]]


def test_the_shortest_cycle_is_the_one_shown() -> None:
    uses = {"a": {"b", "d"}, "b": {"c"}, "c": {"a"}, "d": {"a"}}

    assert cycles_through_all(uses) == [["a", "d", "a"], ["a", "b", "c", "a"]]


@pytest.mark.parametrize("order", [["b", "c"], ["c", "b"]])
def test_the_order_things_are_stored_in_does_not_matter(order: list[str]) -> None:
    uses = {"a": order, "b": ["a", "c"], "c": ["b", "a"]}

    assert cycles_through_all(uses) == [["a", "b", "a"], ["a", "c", "a"]]


def _graph(*symbols: SymbolInfo, calls: list[tuple[str, str]]) -> CodeGraph:
    graph = CodeGraph()
    graph.symbols = {symbol.fq_name: symbol for symbol in symbols}
    graph.edges = [EdgeInfo(source, target, EdgeType.CALLS) for source, target in calls]
    graph.finalize()
    return graph


def _symbol(fq_name: str, module: str, kind: SymbolKind, parent: str | None = None) -> SymbolInfo:
    return SymbolInfo(
        name=fq_name.split(".")[-1],
        kind=kind,
        fq_name=fq_name,
        file_path=f"{module}.py",
        start_line=1,
        end_line=3,
        namespace=module,
        parent_fq_name=parent,
    )


def _cycle_findings(graph: CodeGraph) -> list[str]:
    return [f.rule_id for f in run_health_check(graph).findings if f.rule_id in CYCLE_RULES]


def test_two_modules_of_functions_that_use_each_other_are_reported_once() -> None:
    one = _symbol("m1.one", "m1", SymbolKind.METHOD)
    two = _symbol("m2.two", "m2", SymbolKind.METHOD)

    found = _cycle_findings(_graph(one, two, calls=[("m1.one", "m2.two"), ("m2.two", "m1.one")]))

    assert found == ["MC005"]


def test_classes_of_two_modules_that_use_each_other_are_reported_once() -> None:
    graph = _graph(
        _symbol("m1.A", "m1", SymbolKind.CLASS),
        _symbol("m1.A.run", "m1", SymbolKind.METHOD, "m1.A"),
        _symbol("m2.B", "m2", SymbolKind.CLASS),
        _symbol("m2.B.go", "m2", SymbolKind.METHOD, "m2.B"),
        calls=[("m1.A.run", "m2.B.go"), ("m2.B.go", "m1.A.run")],
    )

    assert _cycle_findings(graph) == ["MC005"]


def test_classes_of_one_module_that_use_each_other_are_reported_once() -> None:
    graph = _graph(
        _symbol("m1.A", "m1", SymbolKind.CLASS),
        _symbol("m1.A.run", "m1", SymbolKind.METHOD, "m1.A"),
        _symbol("m1.B", "m1", SymbolKind.CLASS),
        _symbol("m1.B.go", "m1", SymbolKind.METHOD, "m1.B"),
        calls=[("m1.A.run", "m1.B.go"), ("m1.B.go", "m1.A.run")],
    )

    assert _cycle_findings(graph) == ["DS001"]
