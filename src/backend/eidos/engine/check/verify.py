"""Judge each claim: true, false, or not verifiable.

"False" is said only when the lookup is complete: a file is not in the repository, or a name that
should be the project's own appears nowhere in it. A type's members can be inherited, generated or
declared in another file, and the call graph has gaps, so neither is ever grounds for "false".
"""

from __future__ import annotations

import os
import re
import subprocess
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
_HISTORY = frozenset(
    {"changelog", "changes", "history", "releases", "news"}
    | {"upgrading", "upgrade", "migration", "migrating"}
)
# methods a language or a library gives a type without the code saying so
_GIVEN = frozenset({"toString", "equals", "hashCode", "ToString", "Equals", "GetHashCode"})
# the compiler has these; a repository rarely does
_HEADERS = (".h", ".hpp")
# a name made of several words: apply_discount, applyDiscount
_COMPOUND = re.compile(r"[A-Za-z0-9]_[A-Za-z]|[a-z0-9][A-Z]")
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


def _git(root: Path, *arguments: str) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(
            ["git", "-C", str(root), *arguments], capture_output=True, encoding="utf-8"
        )
    except OSError:
        return None


def _listed_by_git(root: Path) -> list[str] | None:
    """The files a fresh checkout would have, plus new ones; None outside a git repository."""
    result = _git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    if result is None or result.returncode:
        return None
    return [path for path in result.stdout.split("\0") if path and (root / path).is_file()]


class _Code:
    """What the folder holds, gathered once for all documents."""

    def __init__(self, root: Path) -> None:
        self.root = root
        on_disk = list(walk(root))
        self.files = [path for path, is_folder in on_disk if not is_folder]
        self.folders = [path for path, is_folder in on_disk if is_folder]
        # here, but not in a fresh checkout: the same documents must be judged the same everywhere
        self.local_only: list[str] = []
        listed = _listed_by_git(root)
        if listed is not None:
            kept = set(listed)
            folders = {parent.as_posix() for path in listed for parent in Path(path).parents}
            self.local_only = [p for p, _ in on_disk if p not in kept and p not in folders]
            self.files = listed
            self.folders = sorted(folders - {"."})
        known = set(self.files)
        records = [record for record in scan_files(root) if record["path"] in known]
        self.graph: CodeGraph = analyze_snapshot_files(root, records)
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

    def _words(self) -> set[str]:
        """Every identifier in every file that is not a document, whatever its language."""
        words: set[str] = set()
        for path in self.files:
            full = self.root / path
            if path.lower().endswith(_NOT_CODE) or full.stat().st_size > MAX_FILE_SIZE:
                continue
            words.update(_WORD.findall(full.read_text(encoding="utf-8", errors="ignore")))
        return words

    def find_path(self, claimed: str) -> str | None:
        wanted = claimed.removeprefix("./").rstrip("/")
        candidates = self.folders if claimed.endswith("/") else self.files + self.folders
        return next((p for p in candidates if p == wanted or p.endswith("/" + wanted)), None)

    def find_symbols(self, name: str) -> list[SymbolInfo]:
        return [s for fq, s in self.symbols.items() if fq == name or fq.endswith("." + name)]

    def is_module(self, name: str) -> bool:
        return any(module == name or module.endswith("." + name) for module in self.modules)

    def is_local_only(self, claimed: str) -> bool:
        wanted = claimed.removeprefix("./").rstrip("/")
        if any(p == wanted or p.endswith("/" + wanted) for p in self.local_only):
            return True
        result = _git(self.root, "check-ignore", "-q", "--", claimed)
        return result is not None and result.returncode == 0

    def is_ours(self, owner: str) -> bool:
        """Whether every member of `owner` is written somewhere in this repository."""
        types = [s for s in self.find_symbols(owner) if s.kind in _TYPES]
        if not types:
            return self.is_module(owner)
        inherits = any(
            edge.source_fq_name in {s.fq_name for s in types}
            and edge.edge_type in (EdgeType.INHERITS, EdgeType.IMPLEMENTS)
            for edge in self.graph.edges
        )
        return not inherits and not any(s.base_types for s in types)


def _location(symbol: SymbolInfo) -> str:
    return f"{symbol.file_path}:{symbol.start_line}"


def _judge_path(code: _Code, claim: Claim) -> tuple[str, str]:
    found = code.find_path(claim.text)
    if found:
        return "true", found
    if claim.text.endswith(_HEADERS):
        return "unverified", "may be a system header"
    if code.is_local_only(claim.text):
        return "unverified", "ignored by git"
    return "false", "no such file or folder"


def _judge_symbol(code: _Code, claim: Claim) -> tuple[str, str]:
    called = claim.text.endswith("()")
    name = claim.text.removesuffix("()").replace("::", ".")
    symbols = code.find_symbols(name)
    if symbols:
        return "true", _location(symbols[0])
    if not called:
        return ("true", name) if code.is_module(name) else ("unverified", "")
    owner, _, member = name.rpartition(".")
    given = member in _GIVEN or member.startswith("__")
    # "assert" or "sorted" may come from any library; "apply_discount" is someone's own name
    ours = code.is_ours(owner) if owner else bool(_COMPOUND.search(member))
    if member not in code.words and not given and ours:
        return "false", f"'{member}' appears nowhere in the code"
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
        and not _HISTORY.intersection(re.split(r"[-_. ]+", Path(path).stem.lower()))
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
