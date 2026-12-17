"""
Graph builder: constructs call graph and module dependency graph
from extracted file analyses.
"""

from __future__ import annotations

import builtins
import logging
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any

from eidos.engine.graph.models import (
    EdgeInfo,
    EdgeType,
    FileAnalysis,
    ModuleInfo,
    SymbolInfo,
    SymbolKind,
)

logger = logging.getLogger(__name__)

# a call on one of these, or on nothing where the language allows it, may mean the own class
_OWN_RECEIVERS = frozenset({None, "self", "this", "cls", "Self"})
_BUILTINS = frozenset(dir(builtins))
# names that mean a standard library or the platform, without an import that says so
_OUTSIDE = frozenset({"console", "std", "window", "document", "process"})
# languages that call into one another; any other file extension is a language of its own
_LANGUAGES = {
    ".pyi": ".py",
    **dict.fromkeys((".tsx", ".js", ".jsx", ".mjs", ".cjs"), ".ts"),
    **dict.fromkeys((".h", ".cc", ".cpp", ".cxx", ".hh", ".hpp"), ".c"),
}
_TYPE_KINDS = frozenset(
    {SymbolKind.CLASS, SymbolKind.INTERFACE, SymbolKind.STRUCT, SymbolKind.ENUM, SymbolKind.RECORD}
)


@dataclass
class _Names:
    """The ways to look up the symbols of one language."""

    symbols: list[SymbolInfo]
    suffixes: dict[str, str]  # "Class.method" and "method" -> fq_name
    free: dict[str, list[SymbolInfo]]  # callable by their name alone
    members: dict[str, list[SymbolInfo]]


@dataclass
class CodeGraph:
    """
    Complete code graph for a snapshot.

    Provides lookup methods for navigating symbols, edges, modules,
    and computing graph neighborhoods.
    """

    symbols: dict[str, SymbolInfo] = field(default_factory=dict)  # fq_name -> SymbolInfo
    edges: list[EdgeInfo] = field(default_factory=list)
    modules: dict[str, ModuleInfo] = field(default_factory=dict)  # namespace -> ModuleInfo
    dependencies: list[Any] = field(default_factory=list)  # DependencyInfo objects
    files: dict[str, FileAnalysis] = field(default_factory=dict)  # path -> FileAnalysis

    # Adjacency lists (built by finalize())
    _callers: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))
    _callees: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))
    _children: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))

    def add_file_analysis(self, analysis: FileAnalysis) -> None:
        """Merge a single file's analysis results into the graph."""
        self.files[analysis.path] = analysis
        for sym in analysis.symbols:
            self.symbols[sym.fq_name] = sym
        self.edges.extend(analysis.edges)

    def finalize(self, resolve_calls: bool = True) -> None:
        """Build adjacency lists and module graph after all files are added.

        `resolve_calls` is off for a graph read back from storage: its calls are resolved.
        """
        if resolve_calls:
            self._resolve_call_targets()
        self._callers = defaultdict(list)
        self._callees = defaultdict(list)
        self._children = defaultdict(list)

        for edge in self.edges:
            if edge.edge_type == EdgeType.CALLS:
                self._callees[edge.source_fq_name].append(edge.target_fq_name)
                self._callers[edge.target_fq_name].append(edge.source_fq_name)
            elif edge.edge_type == EdgeType.CONTAINS:
                self._children[edge.source_fq_name].append(edge.target_fq_name)

        self._build_modules()

    def _resolve_call_targets(self) -> None:
        """Resolve short names in edges to full fq_names, never across languages."""
        symbols: dict[str, list[SymbolInfo]] = defaultdict(list)
        for symbol in self.symbols.values():
            symbols[_language(symbol.file_path)].append(symbol)
        edges: dict[str, list[EdgeInfo]] = defaultdict(list)
        for edge in self.edges:
            if edge.target_fq_name not in self.symbols:
                edges[_language(edge.file_path)].append(edge)
        for language, unresolved in edges.items():
            self._resolve_within(symbols.get(language, []), unresolved)

    def _resolve_within(self, symbols: list[SymbolInfo], edges: list[EdgeInfo]) -> None:
        """Resolve the edges of one language against its own symbols."""
        names = _Names(
            symbols=symbols,
            suffixes=_suffixes(symbols),
            free=self._free_symbols_by_name(symbols),
            members=self._members_by_name(symbols),
        )
        for edge in edges:
            resolved = self._target_of(edge, names)
            if resolved:
                edge.target_fq_name = resolved

    def _target_of(self, edge: EdgeInfo, names: _Names) -> str | None:
        """The symbol an edge means, or None when that cannot be told."""
        name = edge.target_fq_name
        if edge.edge_type == EdgeType.IMPORTS:
            return _imported(name, names.symbols)
        if edge.edge_type != EdgeType.CALLS:
            return names.suffixes.get(name)
        if edge.receiver == "":
            return self._plain_call(edge, names.free.get(name, []))
        if edge.receiver in _OWN_RECEIVERS:
            return self._own_member(edge.source_fq_name, name) or names.suffixes.get(name)
        return self._on_receiver(edge, names.free.get(name, []), names.members.get(name, []))

    def _plain_call(self, edge: EdgeInfo, candidates: list[SymbolInfo]) -> str | None:
        """A plain call cannot mean a method: unresolved is better than wrong."""
        if edge.file_path.endswith(".py") and edge.target_fq_name in _BUILTINS:
            # another file's "open" is not what "open(path)" means here
            candidates = [s for s in candidates if s.file_path == edge.file_path]
        return self._pick_free(candidates, edge.file_path)

    def _is_member(self, symbol: SymbolInfo) -> bool:
        parent = self.symbols.get(symbol.parent_fq_name or "")
        return parent is not None and parent.kind in _TYPE_KINDS

    def _free_symbols_by_name(self, symbols: list[SymbolInfo]) -> dict[str, list[SymbolInfo]]:
        """Functions and types that can be called by their name alone."""
        by_name: dict[str, list[SymbolInfo]] = defaultdict(list)
        for symbol in symbols:
            if not self._is_member(symbol):
                by_name[symbol.name].append(symbol)
        return by_name

    def _members_by_name(self, symbols: list[SymbolInfo]) -> dict[str, list[SymbolInfo]]:
        by_name: dict[str, list[SymbolInfo]] = defaultdict(list)
        for symbol in symbols:
            if self._is_member(symbol):
                by_name[symbol.name].append(symbol)
        return by_name

    def _on_receiver(
        self, edge: EdgeInfo, free: list[SymbolInfo], members: list[SymbolInfo]
    ) -> str | None:
        """What `receiver.name()` means: the receiver names a type or a module of ours, or there is
        only one method it could be. A library's name, or several candidates, stays open."""
        analysis = self.files.get(edge.file_path)
        receiver = str(edge.receiver).replace("::", ".")
        meant = analysis.aliases.get(receiver, receiver) if analysis else receiver
        last = _last_part(meant)
        of_type = [s for s in members if (s.parent_fq_name or "").rsplit(".", 1)[-1] == last]
        in_module = [s for s in free if last in _module_names(s)]
        for candidates in (of_type, in_module):
            if len(candidates) == 1:
                return candidates[0].fq_name
        if len(members) == 1 and not _is_outside(receiver, analysis):
            return members[0].fq_name
        return None

    @staticmethod
    def _pick_free(candidates: list[SymbolInfo], file_path: str) -> str | None:
        """The one in the calling file, else the only one there is."""
        local = [symbol for symbol in candidates if symbol.file_path == file_path]
        chosen = local or candidates
        return chosen[0].fq_name if len(chosen) == 1 else None

    def _own_member(self, caller_fq: str, name: str) -> str | None:
        """The member called `name` of the type the caller belongs to."""
        caller = self.symbols.get(caller_fq)
        if caller is None or not caller.parent_fq_name:
            return None
        candidate = f"{caller.parent_fq_name}.{name}"
        return candidate if candidate in self.symbols else None

    def _resolve_key(self, name: str, lookup: dict[str, list[str]]) -> str:
        """Resolve a name to its full key in a dict, supporting suffix match."""
        if name in lookup:
            return name
        # Try suffix match: find a key ending with '.Name'
        suffix = "." + name
        for key in lookup:
            if key.endswith(suffix) or key == name:
                return key
        return name

    def get_callers(self, fq_name: str) -> list[str]:
        """Return symbols that call the given symbol."""
        key = self._resolve_key(fq_name, self._callers)
        return list(self._callers.get(key, []))

    def get_callees(self, fq_name: str) -> list[str]:
        """Return symbols that the given symbol calls."""
        key = self._resolve_key(fq_name, self._callees)
        return list(self._callees.get(key, []))

    def get_children(self, fq_name: str) -> list[str]:
        """Return child symbols (members of a class)."""
        return list(self._children.get(fq_name, []))

    def get_neighborhood(self, fq_name: str, depth: int = 2) -> set[str]:
        """
        BFS expansion from a symbol up to `depth` hops via call edges.
        Returns set of reachable symbol fq_names.
        """
        visited: set[str] = {fq_name}
        frontier: set[str] = {fq_name}
        for _ in range(depth):
            frontier = self._neighbours(frontier) - visited
            visited |= frontier
            if not frontier:
                break
        return visited

    def _neighbours(self, names: set[str]) -> set[str]:
        """Everything one call away from any of `names`, either way."""
        return {
            other for name in names for other in self.get_callers(name) + self.get_callees(name)
        }

    def get_symbols_by_kind(self, kind: SymbolKind) -> list[SymbolInfo]:
        """Return all symbols of a given kind."""
        return [s for s in self.symbols.values() if s.kind == kind]

    def get_symbols_in_file(self, file_path: str) -> list[SymbolInfo]:
        """Return all symbols declared in a given file."""
        return [s for s in self.symbols.values() if s.file_path == file_path]

    def fan_in(self, fq_name: str) -> int:
        """Number of distinct callers."""
        key = self._resolve_key(fq_name, self._callers)
        return len(set(self._callers.get(key, [])))

    def fan_out(self, fq_name: str) -> int:
        """Number of distinct callees."""
        key = self._resolve_key(fq_name, self._callees)
        return len(set(self._callees.get(key, [])))

    def _build_modules(self) -> None:
        """Group symbols and files into namespace-based modules."""
        ns_files: dict[str, set[str]] = defaultdict(set)
        ns_symbols: dict[str, list[str]] = defaultdict(list)
        ns_deps: dict[str, set[str]] = defaultdict(set)

        for path, fa in self.files.items():
            ns = fa.namespace or _folder_module(path)
            ns_files[ns].add(path)
            for directive in fa.using_directives:
                if directive != ns:
                    ns_deps[ns].add(directive)

        for sym in self.symbols.values():
            ns = sym.namespace or _folder_module(sym.file_path)
            ns_symbols[ns].append(sym.fq_name)

        all_namespaces = set(ns_files.keys()) | set(ns_symbols.keys())
        for ns in all_namespaces:
            self.modules[ns] = ModuleInfo(
                name=ns,
                file_count=len(ns_files.get(ns, set())),
                symbol_count=len(ns_symbols.get(ns, [])),
                files=sorted(ns_files.get(ns, set())),
                dependencies=sorted(ns_deps.get(ns, set())),
            )


def _module_names(symbol: SymbolInfo) -> set[str]:
    """What code may call the module holding `symbol`: its namespace, file or folder name."""
    path = symbol.file_path.replace("\\", "/").split("/")
    names = {path[-1].rsplit(".", 1)[0], symbol.namespace.rsplit(".", 1)[-1]}
    names.update(path[-2:-1])
    return names - {""}


def _suffixes(symbols: list[SymbolInfo]) -> dict[str, str]:
    """E.g. "GameEngine.start" and "start" -> "com.galactic.core.GameEngine.start"."""
    found: dict[str, str] = {}
    for symbol in symbols:
        parts = symbol.fq_name.rsplit(".", 2)
        if len(parts) >= 2:
            found[f"{parts[-2]}.{parts[-1]}"] = symbol.fq_name
        found[parts[-1]] = symbol.fq_name  # just the method name (last resort)
    return found


def _language(path: str) -> str:
    extension = PurePosixPath(path.replace("\\", "/")).suffix.lower()
    return _LANGUAGES.get(extension, extension)


def _imported(name: str, symbols: list[SymbolInfo]) -> str | None:
    """The one symbol an import names in full. A single word is a module or a library: it does
    not mean whatever happens to end in it."""
    if "." not in name:
        return None
    found = [s.fq_name for s in symbols if s.fq_name.endswith(f".{name}")]
    return found[0] if len(found) == 1 else None


def _last_part(module: str) -> str:
    """ "shop.cart", "x/cart" and "./cart.js" are all called "cart"."""
    if "/" in module:
        return PurePosixPath(module).stem
    return module.rsplit(".", 1)[-1]


def _is_outside(receiver: str, analysis: FileAnalysis | None) -> bool:
    """Whether `receiver` is a library's name: a well-known one, a type nobody here declares
    (they are capitalised), or something imported that is not one of our types or modules."""
    first = receiver.split(".", 1)[0]
    if first in _OUTSIDE or first[:1].isupper():
        return True
    imported = analysis.using_directives if analysis else []
    return first in {_last_part(name) for name in imported}


def build_graph(analyses: list[FileAnalysis]) -> CodeGraph:
    """
    Build a complete code graph from a list of file analyses.

    This is the main entry point for constructing the graph after
    parsing all C# files in a snapshot.
    """
    graph = CodeGraph()
    for analysis in analyses:
        graph.add_file_analysis(analysis)
    graph.finalize()
    logger.info(
        "Graph built: %d symbols, %d edges, %d modules",
        len(graph.symbols),
        len(graph.edges),
        len(graph.modules),
    )
    return graph


def _folder_module(file_path: str) -> str:
    """Derive a module name from file path when no namespace is declared."""
    parts = file_path.replace("\\", "/").split("/")
    if len(parts) > 1:
        return "/".join(parts[:-1])
    return "<root>"
