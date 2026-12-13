"""
Abstract base for language parsers.

Every language parser must implement ``parse_file`` which takes raw bytes
and a relative path and returns a :class:`FileAnalysis`.  Parsers are
registered via :mod:`eidos.engine.languages.parser_registry`.

To add a new language:
1. Create ``<lang>_parser.py`` implementing :class:`LanguageParser`.
2. Register it in ``parser_registry.py``.
3. Map the file extensions in ``core/ingestion.py`` ``LANGUAGE_MAP``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from tree_sitter import Node

from eidos.engine.graph.models import FileAnalysis


class LanguageParser(ABC):
    """Interface that every language parser must implement."""

    @property
    @abstractmethod
    def language_id(self) -> str:
        """Short identifier for the language (e.g. ``'csharp'``, ``'java'``)."""
        ...

    @abstractmethod
    def parse_file(self, source: bytes, file_path: str) -> FileAnalysis:
        """
        Parse a single source file and return its analysis.

        Args:
            source: Raw file content as bytes (UTF-8).
            file_path: Relative path inside the repo.

        Returns:
            A :class:`FileAnalysis` with symbols, edges, and metadata.
        """
        ...


def call_receiver(call: Node, source: bytes) -> str | None:
    """What a call was made on, as written ("this", "store"); None for a call by name alone."""
    function = call.child_by_field_name("function")
    if function is None:
        return None
    # the field that holds the owner differs between grammars
    for field in ("object", "expression", "argument", "operand", "value", "scope", "path"):
        owner = function.child_by_field_name(field)
        if owner is not None:
            return source[owner.start_byte : owner.end_byte].decode("utf-8", errors="replace")
    return None


def _text(node: Node, source: bytes) -> str:
    return source[node.start_byte : node.end_byte].decode("utf-8", errors="replace")


def _alias_of(node: Node, source: bytes) -> tuple[str, str] | None:
    """(local name, what it stands for) if `node` renames an import."""
    if node.type == "aliased_import":  # Python
        name, alias = node.child_by_field_name("name"), node.child_by_field_name("alias")
    elif node.type == "import_spec":  # Go
        alias, name = node.child_by_field_name("name"), node.child_by_field_name("path")
    elif node.type == "import_statement":  # TypeScript: import * as u from "./utils"
        name = node.child_by_field_name("source")
        clauses = [c for c in node.children if c.type == "import_clause"]
        parts = [c for clause in clauses for c in clause.children]
        names = [c for part in parts if part.type == "namespace_import" for c in part.children]
        alias = next((c for c in parts + names if c.type == "identifier"), None)
    else:
        return None
    if name is None or alias is None:
        return None
    return _text(alias, source), _text(name, source).strip("\"'")


def import_aliases(root: Node, source: bytes) -> dict[str, str]:
    """The names a file gives to the things it imports."""
    aliases: dict[str, str] = {}
    pending = [root]
    while pending:
        node = pending.pop()
        found = _alias_of(node, source)
        if found:
            aliases[found[0]] = found[1]
        pending.extend(node.children)
    return aliases
