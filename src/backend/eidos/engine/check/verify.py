"""Judge each claim: true, false, or not verifiable.

"False" is said only when the lookup is complete: a file is not in the folder, or a name appears
nowhere in the code. The call graph is not complete, so a missing call is never "false".
"""

from __future__ import annotations

import os
import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from fnmatch import fnmatch
from pathlib import Path

from eidos.engine.analyze import analyze_snapshot_files
from eidos.engine.check.claims import Claim, find_claims
from eidos.engine.files import MAX_FILE_SIZE, scan_files
from eidos.engine.graph.graph_builder import CodeGraph
from eidos.engine.graph.models import EdgeType, SymbolInfo, SymbolKind

# folders that hold other people's code or build caches
_NOT_OURS = frozenset(
    {".git", "node_modules", ".venv", "venv", "__pycache__", ".next"}
    | {".mypy_cache", ".ruff_cache", ".pytest_cache"}
)
_NOT_CODE = (".md", ".markdown", ".rst", ".txt")
# they record the past, so what they name may rightly be gone
_HISTORY = ("changelog", "changes", "history", "releases", "release_notes")
_TYPES = (SymbolKind.CLASS, SymbolKind.INTERFACE, SymbolKind.STRUCT, SymbolKind.RECORD)
_WORD = re.compile(r"[A-Za-z_]\w*")


@dataclass(frozen=True)
class CheckResult:
    document: str
    line: int
    claim: str
    verdict: str  # "true", "false" or "unverified"
    evidence: str = ""  # where it was seen, or why it was judged false


def walk(root: Path) -> Iterator[tuple[str, bool]]:
    """Every path under `root` as (relative path, is a folder)."""
    for folder, folders, files in os.walk(root):
        folders[:] = [name for name in folders if name not in _NOT_OURS]
        for name in folders + files:
            relative = (Path(folder) / name).relative_to(root).as_posix()
            yield relative, name in folders


class _Code:
    """What the folder holds, gathered once for all documents."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.graph: CodeGraph = analyze_snapshot_files(root, scan_files(root))
        entries = list(walk(root))
        self.folders = [path for path, is_folder in entries if is_folder]
        self.files = [path for path, is_folder in entries if not is_folder]
        self.words = self._words()
        # "src.shop.__init__.f" is written "shop.f" by people
        self.symbols = {
            fq.replace("::", ".").replace(".__init__.", "."): symbol
            for fq, symbol in self.graph.symbols.items()
        }
        self.modules = {
            Path(path).with_suffix("").as_posix().removesuffix("/__init__").replace("/", ".")
            for path in self.files + self.folders
        }

    def _words_of(self, file_path: str) -> set[str]:
        source = self.root / file_path
        return set(_WORD.findall(source.read_text(encoding="utf-8", errors="ignore")))

    def _words(self) -> set[str]:
        """Every identifier in every file that is not a document, whatever its language."""
        words: set[str] = set()
        for path in self.files:
            if (
                path.lower().endswith(_NOT_CODE)
                or (self.root / path).stat().st_size > MAX_FILE_SIZE
            ):
                continue
            words |= self._words_of(path)
        return words

    def find_path(self, claimed: str) -> str | None:
        wanted = claimed.removeprefix("./").rstrip("/")
        candidates = self.folders if claimed.endswith("/") else self.files + self.folders
        return next((p for p in candidates if p == wanted or p.endswith("/" + wanted)), None)

    def find_symbols(self, name: str) -> list[SymbolInfo]:
        return [s for fq, s in self.symbols.items() if fq == name or fq.endswith("." + name)]

    def is_module(self, name: str) -> bool:
        return any(module == name or module.endswith("." + name) for module in self.modules)

    def lacks_member(self, owner: str, member: str) -> bool:
        """True only if `owner` is one type of ours that cannot have inherited `member`."""
        types = [s for s in self.find_symbols(owner) if s.kind in _TYPES]
        if len(types) != 1 or types[0].base_types:
            return False
        inherits = any(
            edge.source_fq_name == types[0].fq_name
            and edge.edge_type in (EdgeType.INHERITS, EdgeType.IMPLEMENTS)
            for edge in self.graph.edges
        )
        return not inherits and member not in self._words_of(types[0].file_path)


def _location(symbol: SymbolInfo) -> str:
    return f"{symbol.file_path}:{symbol.start_line}"


def _judge_path(code: _Code, claim: Claim) -> tuple[str, str]:
    found = code.find_path(claim.text)
    return ("true", found) if found else ("false", "no such file or folder")


def _judge_symbol(code: _Code, claim: Claim) -> tuple[str, str]:
    called = claim.text.endswith("()")
    name = claim.text.removesuffix("()").replace("::", ".")
    symbols = code.find_symbols(name)
    if symbols:
        return "true", _location(symbols[0])
    if not called:
        return ("true", name) if code.is_module(name) else ("unverified", "")
    owner, _, member = name.rpartition(".")
    if member not in code.words:
        return "false", f"'{member}' appears nowhere in the code"
    if owner and code.lacks_member(owner, member):
        return "false", f"{owner} has no '{member}'"
    return "unverified", ""


def _judge_call(code: _Code, claim: Claim) -> tuple[str, str]:
    callers = code.find_symbols(claim.text.removesuffix("()").replace("::", "."))
    callees = code.find_symbols(claim.callee.removesuffix("()").replace("::", "."))
    wanted = {(a.fq_name, b.fq_name) for a in callers for b in callees}
    for edge in code.graph.edges:
        if (
            edge.edge_type == EdgeType.CALLS
            and (edge.source_fq_name, edge.target_fq_name) in wanted
        ):
            return "true", f"{edge.file_path}:{edge.line}"
    return "unverified", ""


_JUDGES = {"path": _judge_path, "symbol": _judge_symbol, "call": _judge_call}


def find_documents(root: Path, exclude: Iterable[str] = ()) -> list[Path]:
    """The Markdown files under `root`, leaving out those matching a pattern in `exclude`."""
    patterns = list(exclude)
    return sorted(
        root / path
        for path, is_folder in walk(root)
        if not is_folder
        and path.lower().endswith((".md", ".markdown"))
        and Path(path).stem.lower() not in _HISTORY
        and not any(fnmatch(path, pattern) for pattern in patterns)
    )


def check_documents(root: Path, documents: Iterable[Path]) -> list[CheckResult]:
    """Check each document's claims against the code under `root`."""
    code = _Code(root)
    results: list[CheckResult] = []
    for document in documents:
        text = document.read_text(encoding="utf-8", errors="replace")
        name = document.resolve().relative_to(root.resolve()).as_posix()
        for claim in find_claims(text):
            verdict, evidence = _JUDGES[claim.kind](code, claim)
            label = f"{claim.text} calls {claim.callee}" if claim.kind == "call" else claim.text
            results.append(CheckResult(name, claim.line, label, verdict, evidence))
    return results
