"""React code is used by being written as a tag, passed by name, or exported."""

from __future__ import annotations

import pytest

from eidos.engine.graph.graph_builder import build_graph
from eidos.engine.graph.models import EdgeType, FileAnalysis
from eidos.engine.languages.typescript_parser import parse_file
from eidos.engine.rules.code_health import run_health_check


def _parse(code: str, path: str = "ui/page.tsx") -> FileAnalysis:
    return parse_file(code.encode(), path, tsx=path.endswith("x"))


def _links(analysis: FileAnalysis, kind: EdgeType) -> set[tuple[str, str]]:
    return {
        (edge.source_fq_name, edge.target_fq_name)
        for edge in analysis.edges
        if edge.edge_type == kind
    }


def _exported(code: str) -> set[str]:
    return {symbol.name for symbol in _parse(code).symbols if "export" in symbol.modifiers}


def test_a_component_written_as_a_tag_is_called() -> None:
    found = _parse("function Page() { return <Shell><Row a={1} /></Shell>; }")

    assert _links(found, EdgeType.CALLS) == {("ui.page.Page", "Shell"), ("ui.page.Page", "Row")}


def test_an_html_tag_is_not() -> None:
    assert _links(_parse("function Page() { return <div><br /></div>; }"), EdgeType.CALLS) == set()


def test_a_component_of_an_object_keeps_the_object() -> None:
    found = _parse("function Page() { return <menu.Item />; }")

    edge = next(edge for edge in found.edges if edge.edge_type == EdgeType.CALLS)
    assert (edge.receiver, edge.target_fq_name) == ("menu", "Item")


def test_a_function_passed_by_name_is_used() -> None:
    found = _parse(
        """
        function save() {}
        const asRow = (item) => item;
        function Page({ items, other }) {
          return <form onSubmit={save} title={other}>{items.map(asRow)}</form>;
        }
        """
    )

    assert _links(found, EdgeType.USES) == {
        ("ui.page.Page", "ui.page.save"),
        ("ui.page.Page", "ui.page.asRow"),
    }


@pytest.mark.parametrize(
    "code",
    [
        "export function one() {}",
        "export default function one() {}",
        "export const one = () => 1;",
        "function one() {}\nexport { one };",
        "function one() {}\nexport { one as two };",
        "function one() {}\nexport default one;",
        "export type one = string;",
        "export interface one {}",
        "export enum one { A }",
        "export abstract class one {}",
    ],
)
def test_every_way_to_export_is_seen(code: str) -> None:
    assert _exported(code) == {"one"}


def test_names_exported_from_another_file_do_not_mark_ours() -> None:
    assert _exported("function one() {}\nexport { one } from './other';") == set()


def test_a_class_is_marked_once() -> None:
    assert _parse("export class A {}").symbols[0].modifiers == ["export"]


def test_only_the_function_nobody_uses_is_dead() -> None:
    page = _parse(
        """
        import { Row } from './row';
        function Title() { return <h1 />; }
        function forgotten() {}
        export default function Page() { return <Row head={<Title />} />; }
        """
    )
    row = _parse(
        "function Cell() { return <td />; }\nexport function Row() { return <Cell />; }",
        "ui/row.tsx",
    )

    findings = run_health_check(build_graph([page, row])).findings

    assert [f.symbol_fq_name for f in findings if f.rule_id == "DC001"] == ["ui.page.forgotten"]


def test_an_exported_function_without_documentation_is_still_reported() -> None:
    findings = run_health_check(build_graph([_parse("export function one() {}")])).findings

    assert "DOC001" in {f.rule_id for f in findings}
