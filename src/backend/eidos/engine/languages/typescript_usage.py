"""How TypeScript code is used other than by a call: as a tag, passed by name, or exported."""

from __future__ import annotations

from collections.abc import Iterator

from tree_sitter import Node

from eidos.engine.graph.models import EdgeInfo, EdgeType, FileAnalysis, SymbolKind

COMPONENT_TAGS = ("jsx_opening_element", "jsx_self_closing_element")
# where a name alone hands a function over: `onClick={save}`, `items.map(asRow)`
_HANDS_OVER = ("jsx_expression", "arguments")


def _text(node: Node | None) -> str:
    return (node.text or b"").decode("utf-8", errors="replace") if node else ""


def component_used(tag: Node, caller: str, file_path: str) -> EdgeInfo | None:
    """`<Row/>` calls `Row`. A name in lower case, like `<div>`, is HTML."""
    name = tag.child_by_field_name("name")
    if name is None:
        return None
    owner = _text(name.child_by_field_name("object"))
    component = _text(name.child_by_field_name("property")) if owner else _text(name)
    if not owner and not component[:1].isupper():
        return None
    return EdgeInfo(
        source_fq_name=caller,
        target_fq_name=component,
        receiver=owner,
        edge_type=EdgeType.CALLS,
        file_path=file_path,
        line=tag.start_point[0] + 1,
    )


def link_functions_passed_by_name(root: Node, analysis: FileAnalysis) -> None:
    """Only functions of this file: one from another file is exported there, which is use enough."""
    functions = {
        symbol.name: symbol
        for symbol in analysis.symbols
        if symbol.kind == SymbolKind.METHOD and symbol.parent_fq_name is None
    }
    for node in _handed_over(root):
        line = node.start_point[0] + 1
        passed = functions.get(_text(node))
        user = next((f for f in functions.values() if f.start_line <= line <= f.end_line), None)
        if passed and user and passed is not user:
            analysis.edges.append(
                EdgeInfo(user.fq_name, passed.fq_name, EdgeType.USES, analysis.path, line)
            )


def _handed_over(root: Node) -> Iterator[Node]:
    waiting = [root]
    while waiting:
        node = waiting.pop()
        waiting.extend(node.children)
        if node.type in _HANDS_OVER:
            yield from (child for child in node.children if child.type == "identifier")


def mark_exports(root: Node, analysis: FileAnalysis) -> None:
    exported = {name for node in root.children for name in _exported_by(node)}
    for symbol in analysis.symbols:
        if symbol.parent_fq_name is None and symbol.name in exported:
            symbol.modifiers.append("export")


def _exported_by(statement: Node) -> Iterator[str]:
    """The names of this file that one top-level statement exports."""
    if statement.type != "export_statement" or statement.child_by_field_name("source"):
        return
    for child in statement.children:
        if child.type == "identifier":
            yield _text(child)
        elif child.type in ("export_clause", "lexical_declaration"):
            yield from (_text(part.child_by_field_name("name")) for part in child.named_children)
        else:
            yield _text(child.child_by_field_name("name"))
