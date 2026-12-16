"""What several documents need."""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import Any

from eidos.engine.docs.models import Citation, DocSection

# Types considered "types" (classes, interfaces, structs)
TYPE_KINDS = {"class", "interface", "struct", "record", "enum"}


def listed(
    heading: str, lines: list[str], otherwise: str, citations: Iterable[Citation] = ()
) -> DocSection:
    """A section of one line for each item, or a sentence saying that there is none."""
    body = "\n".join(lines) if lines else otherwise
    return DocSection(heading=heading, body=body, citations=list(citations))


def cite(symbol: dict[str, Any], *, to_end: bool = False) -> Citation:
    return Citation(
        file_path=symbol.get("file_path", ""),
        symbol_fq_name=symbol.get("fq_name", ""),
        start_line=symbol.get("start_line", 0),
        end_line=symbol.get("end_line", 0) if to_end else 0,
    )


def in_module(symbols: list[dict[str, Any]], module_name: str) -> list[dict[str, Any]]:
    return [s for s in symbols if s.get("namespace") == module_name]


def find_summary(summaries: list[dict[str, Any]], scope_type: str, scope_id: str) -> str:
    """Find a summary's purpose text by scope type and id."""
    for s in summaries:
        if s.get("scope_type") == scope_type and s.get("scope_id") == scope_id:
            return _purpose(s.get("summary", {}))
    return ""


def _purpose(data: Any) -> str:
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except (json.JSONDecodeError, TypeError):
            return str(data)
    return str(data.get("purpose", ""))
