"""What a review needs to know about the code, however it was gathered."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from eidos.engine.graph.graph_builder import CodeGraph
from eidos.engine.graph.models import EdgeType


@dataclass
class CodeIndex:
    """Symbols by name, and for each name who calls it (once per call)."""

    symbols: dict[str, dict[str, Any]] = field(default_factory=dict)
    callers: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))
    # calls that match no symbol, by the bare name called: where the callers of a removed one are
    unresolved: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))

    def symbols_in(self, file_path: str) -> list[dict[str, Any]]:
        return [s for s in self.symbols.values() if s["file_path"] == file_path]

    def callers_of(self, fq_name: str) -> list[str]:
        return self.callers.get(fq_name, [])


def index_of(graph: CodeGraph) -> CodeIndex:
    """The index of a freshly analysed folder."""
    index = CodeIndex()
    for fq_name, symbol in graph.symbols.items():
        index.symbols[fq_name] = {
            "fq_name": fq_name,
            "kind": symbol.kind.value,
            "name": symbol.name,
            "file_path": symbol.file_path,
            "start_line": symbol.start_line,
            "end_line": symbol.end_line,
        }
    for edge in graph.edges:
        if edge.edge_type != EdgeType.CALLS:
            continue
        index.callers[edge.target_fq_name].append(edge.source_fq_name)
        if edge.target_fq_name not in graph.symbols:
            name = edge.target_fq_name.replace("::", ".").rsplit(".", 1)[-1]
            index.unresolved[name].append(edge.source_fq_name)
    return index
