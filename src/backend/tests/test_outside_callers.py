"""Code that a test runner or a framework calls is not dead, though nothing in the code calls it."""

from __future__ import annotations

import pytest

from eidos.engine.graph.graph_builder import CodeGraph
from eidos.engine.graph.models import EdgeInfo, EdgeType, SymbolInfo, SymbolKind
from eidos.engine.graph.outside_callers import is_registered, is_test_file
from eidos.engine.rules.code_health import run_health_check
from eidos.engine.rules.scoring import graph_metrics

DEAD_CODE_RULES = {"DC001", "DC002", "DC003", "SM001", "DS002"}


@pytest.mark.parametrize(
    "path",
    [
        "tests/helpers.py",
        "src/backend/tests/conftest.py",
        "conftest.py",
        "pkg/test_queue.py",
        "pkg/queue_test.go",
        "src/lib/api.test.ts",
        "src/lib/api.spec.tsx",
        "src/__tests__/api.ts",
        "e2e/login.ts",
        "src/test/java/com/shop/Cart.java",
        "src/CartTest.java",
        "Shop/CartTests.cs",
        "Shop.Tests/Builder.cs",
        "Tests/Builder.cs",
        "tests\\helpers.py",
    ],
)
def test_files_of_tests_are_recognised(path: str) -> None:
    assert is_test_file(path)


@pytest.mark.parametrize(
    "path",
    [
        "src/latest/news.py",
        "src/contest.py",
        "Latest.cs",
        "attestation/sign.go",
        "src/testimonials.tsx",
        "numpy/testing/utils.py",
        "greatest.java",
    ],
)
def test_other_files_with_those_letters_are_not(path: str) -> None:
    assert not is_test_file(path)


def _symbol(
    name: str, *, file: str = "shop/cart.py", kind: SymbolKind = SymbolKind.METHOD, marks: str = ""
) -> SymbolInfo:
    return SymbolInfo(
        name=name,
        kind=kind,
        fq_name=f"shop.{name}",
        file_path=file,
        start_line=1,
        end_line=3,
        namespace="shop",
        modifiers=[marks] if marks else [],
    )


@pytest.mark.parametrize(
    "decorator",
    ["router.get", "app.task", "event.listens_for", "click.command", "shared_task", "receiver"],
)
def test_a_decorator_that_hands_the_function_over_registers_it(decorator: str) -> None:
    assert is_registered(_symbol("handler", marks=decorator))


@pytest.mark.parametrize(
    "decorator",
    [
        "",
        "public",
        "staticmethod",
        "property",
        "retry",
        "functools.lru_cache",
        "functools.wraps",
        "abc.abstractmethod",
        "contextlib.contextmanager",
        "total.setter",
    ],
)
def test_a_decorator_that_only_wraps_does_not(decorator: str) -> None:
    assert not is_registered(_symbol("handler", marks=decorator))


def _graph(*symbols: SymbolInfo, calls: tuple[tuple[str, str], ...] = ()) -> CodeGraph:
    graph = CodeGraph()
    graph.symbols = {symbol.fq_name: symbol for symbol in symbols}
    graph.edges = [EdgeInfo(f"shop.{a}", f"shop.{b}", EdgeType.CALLS) for a, b in calls]
    graph.finalize()
    return graph


def _dead(graph: CodeGraph) -> set[tuple[str, str]]:
    findings = run_health_check(graph).findings
    return {(f.rule_id, f.symbol_fq_name) for f in findings if f.rule_id in DEAD_CODE_RULES}


def test_fixtures_and_helpers_of_tests_are_not_dead() -> None:
    graph = _graph(
        _symbol("client", file="tests/conftest.py"),
        _symbol("FakeQueue", file="tests/fakes.py", kind=SymbolKind.CLASS),
    )

    assert _dead(graph) == set()


def test_a_route_and_what_it_calls_are_not_dead() -> None:
    graph = _graph(
        _symbol("list_carts", marks="router.get"),
        _symbol("_rows"),
        calls=(("list_carts", "_rows"),),
    )

    assert _dead(graph) == set()


def test_a_function_nobody_calls_is_still_dead() -> None:
    graph = _graph(_symbol("list_carts", marks="router.get"), _symbol("forgotten"))

    assert _dead(graph) == {("DC001", "shop.forgotten"), ("SM001", "shop.forgotten")}


@pytest.mark.parametrize(("file", "expected"), [("tests/cart.py", True), ("latest/cart.py", False)])
def test_a_project_has_tests_only_when_it_has_test_files(file: str, expected: bool) -> None:
    assert graph_metrics(_graph(_symbol("one", file=file)), [])["has_tests"] is expected


def _method(owner: str, name: str) -> SymbolInfo:
    method = _symbol(f"{owner}.{name}")
    method.name, method.parent_fq_name = name, f"shop.{owner}"
    return method


def _rules_of_a_shop(calls: tuple[tuple[str, str], ...]) -> CodeGraph:
    """`Rule.check`, and `Discount.check` that replaces it through a class in between."""
    graph = _graph(
        _symbol("Rule", kind=SymbolKind.CLASS),
        _symbol("PriceRule", kind=SymbolKind.CLASS),
        _symbol("Discount", kind=SymbolKind.CLASS),
        _method("Rule", "check"),
        _method("Discount", "check"),
        _method("Discount", "unused"),
        _symbol("main"),
        calls=calls,
    )
    graph.edges += [
        EdgeInfo("shop.PriceRule", "shop.Rule", EdgeType.INHERITS),
        EdgeInfo("shop.Discount", "shop.PriceRule", EdgeType.INHERITS),
    ]
    graph.finalize()
    return graph


def _dead_functions(graph: CodeGraph) -> set[str]:
    return {name for rule, name in _dead(graph) if rule == "DC001"}


def test_calling_a_method_reaches_those_that_replace_it() -> None:
    graph = _rules_of_a_shop(calls=(("main", "Rule.check"),))

    assert _dead_functions(graph) == {"shop.Discount.unused"}


def test_replacing_a_method_nobody_calls_does_not_make_it_live() -> None:
    graph = _rules_of_a_shop(calls=())

    assert "shop.Discount.check" in _dead_functions(graph)


def test_classes_that_inherit_in_a_circle_do_not_hang_the_search() -> None:
    graph = _rules_of_a_shop(calls=(("main", "Rule.check"),))
    graph.edges.append(EdgeInfo("shop.Rule", "shop.Discount", EdgeType.INHERITS))
    graph.finalize()

    assert _dead_functions(graph) == {"shop.Discount.unused"}
