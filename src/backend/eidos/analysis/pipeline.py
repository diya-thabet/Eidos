"""
Analysis pipeline: parses source files in a snapshot via the language
parser registry, builds a unified code graph, and persists symbols +
edges to the database.

Supports parallel parsing via concurrent.futures for large repos.
"""

from __future__ import annotations

import logging
import os
from concurrent.futures import BrokenExecutor, ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession
from tree_sitter import Language

from eidos.analysis.graph_builder import CodeGraph, build_graph
from eidos.analysis.models import FileAnalysis, SymbolKind
from eidos.analysis.parser_registry import get_parser, supported_languages
from eidos.storage.models import Dependency as DependencyModel
from eidos.storage.models import Edge, Symbol

logger = logging.getLogger(__name__)

# Number of parallel workers for parsing (default: CPU count, capped at 8)
_MAX_WORKERS = min(int(os.environ.get("EIDOS_PARSE_WORKERS", "0")) or os.cpu_count() or 4, 8)


class ParsingFailed(RuntimeError):
    """Parsing could not finish, so there is no result to trust."""


def _parse_single_file(repo_dir_str: str, file_path: str, language: str) -> FileAnalysis | None:
    """Parse a single file (designed to run in a subprocess)."""
    from eidos.analysis.parser_registry import get_parser as _get_parser

    parser = _get_parser(language)
    if parser is None:
        return None

    full_path = Path(repo_dir_str) / file_path
    if not full_path.exists():
        return None

    try:
        source = full_path.read_bytes()
        return parser.parse_file(source, file_path)
    except Exception:
        return None


# -----------------------------------------------------------------------
# Complexity enrichment
# -----------------------------------------------------------------------

# Tree-sitter node types that represent functions/methods across languages
_FUNC_NODE_TYPES: frozenset[str] = frozenset(
    {
        # Python
        "function_definition",
        # Java / C# / C++ / C
        "method_declaration",
        "constructor_declaration",
        "function_definition",
        # TypeScript / TSX
        "function_declaration",
        "method_definition",
        "arrow_function",
        # Go
        "function_declaration",
        "method_declaration",
        # Rust
        "function_item",
    }
)

# Map language id -> tree-sitter Language object (lazy-loaded)
_TS_LANGS: dict[str, Any] = {}


def _get_ts_language(lang: str) -> Any:
    """Get tree-sitter Language for a language id. Cached."""
    if lang in _TS_LANGS:
        return _TS_LANGS[lang]
    try:
        mod: Any = None
        if lang == "python":
            import tree_sitter_python as mod
        elif lang == "java":
            import tree_sitter_java as mod
        elif lang == "csharp":
            import tree_sitter_c_sharp as mod
        elif lang == "typescript":
            import tree_sitter_typescript as _ts_mod

            _TS_LANGS[lang] = Language(_ts_mod.language_typescript())
            return _TS_LANGS[lang]
        elif lang == "tsx":
            import tree_sitter_typescript as _tsx_mod

            _TS_LANGS[lang] = Language(_tsx_mod.language_tsx())
            return _TS_LANGS[lang]
        elif lang == "go":
            import tree_sitter_go as mod
        elif lang == "rust":
            import tree_sitter_rust as mod
        elif lang == "c":
            import tree_sitter_c as mod
        elif lang == "cpp":
            import tree_sitter_cpp as mod
        else:
            return None
        if mod is not None:
            _TS_LANGS[lang] = Language(mod.language())
        return _TS_LANGS.get(lang)
    except Exception:
        return None


def _find_func_nodes(node: Any, results: list[Any]) -> None:
    """Collect all function/method AST nodes in the tree."""
    if node.type in _FUNC_NODE_TYPES:
        results.append(node)
    for child in node.children:
        _find_func_nodes(child, results)


def _enrich_complexity(
    repo_dir: Path,
    analyses: list[FileAnalysis],
    file_records: list[dict[str, Any]],
) -> None:
    """Compute complexity metrics for every function in every file."""
    from tree_sitter import Parser as TSParser

    from eidos.analysis.clone_detection import (
        structural_fingerprint,
    )
    from eidos.analysis.complexity import (
        cognitive_complexity,
        cyclomatic_complexity,
    )

    # Build path -> language lookup
    path_to_lang: dict[str, str] = {f["path"]: f["language"] for f in file_records}

    for analysis in analyses:
        # Only process files with function/method symbols
        func_symbols = [
            s
            for s in analysis.symbols
            if s.kind
            in (
                SymbolKind.METHOD,
                SymbolKind.CONSTRUCTOR,
            )
        ]
        if not func_symbols:
            continue

        lang = path_to_lang.get(analysis.path, "")
        ts_lang = _get_ts_language(lang)
        if ts_lang is None:
            continue

        full_path = repo_dir / analysis.path
        if not full_path.exists():
            continue

        try:
            source = full_path.read_bytes()
        except Exception:
            continue

        parser = TSParser(ts_lang)
        tree = parser.parse(source)

        # Find all function nodes in the AST
        func_nodes: list[Any] = []
        _find_func_nodes(tree.root_node, func_nodes)

        # Match AST nodes to symbols by line number
        for sym in func_symbols:
            for fnode in func_nodes:
                node_start = fnode.start_point[0] + 1  # 0-indexed -> 1-indexed
                node_end = fnode.end_point[0] + 1
                if node_start == sym.start_line or (
                    abs(node_start - sym.start_line) <= 2 and abs(node_end - sym.end_line) <= 2
                ):
                    sym.cyclomatic_complexity = cyclomatic_complexity(fnode)
                    sym.cognitive_complexity = cognitive_complexity(
                        fnode,
                        sym.name,
                    )
                    # Structural fingerprint for clone detection
                    sym._structural_fingerprint = structural_fingerprint(fnode)  # type: ignore[attr-defined]
                    break


def analyze_snapshot_files(repo_dir: Path, file_records: list[dict[str, Any]]) -> CodeGraph:
    """
    Run static analysis on all parseable files in a snapshot directory.

    Uses parallel parsing when file count exceeds the threshold (20 files).
    Falls back to sequential parsing for small repos or when workers=1.

    Args:
        repo_dir: Path to the cloned repo on disk.
        file_records: List of file dicts (from ingestion) with 'path' and 'language'.

    Returns:
        A fully constructed CodeGraph.
    """
    available = supported_languages()

    # Filter to parseable files
    parseable = [f for f in file_records if f.get("language", "") in available]

    # Use parallel parsing for large repos
    if len(parseable) > 20 and _MAX_WORKERS > 1:
        analyses = _parse_parallel(repo_dir, parseable)
    else:
        analyses = _parse_sequential(repo_dir, parseable)

    # Compute cyclomatic + cognitive complexity for every function/method
    _enrich_complexity(repo_dir, analyses, parseable)

    graph = build_graph(analyses)

    # Scan dependency manifests
    from eidos.analysis.dependency_parser import scan_dependencies

    graph.dependencies = scan_dependencies(repo_dir)

    logger.info(
        "Analysis complete: %d files, %d symbols, %d edges, %d deps (workers=%d)",
        len(analyses),
        len(graph.symbols),
        len(graph.edges),
        len(graph.dependencies),
        _MAX_WORKERS if len(parseable) > 20 else 1,
    )
    return graph


def _parse_sequential(repo_dir: Path, file_records: list[dict[str, Any]]) -> list[FileAnalysis]:
    """Parse files one-by-one (for small repos or single-worker mode)."""
    analyses: list[FileAnalysis] = []
    for file_info in file_records:
        parser = get_parser(file_info["language"])
        if parser is None:
            continue
        file_path = repo_dir / file_info["path"]
        if not file_path.exists():
            logger.warning("File not found on disk: %s", file_path)
            continue
        try:
            source = file_path.read_bytes()
            analysis = parser.parse_file(source, file_info["path"])
            analyses.append(analysis)
        except Exception:
            logger.exception("Failed to parse %s", file_info["path"])
    return analyses


def _parse_parallel(repo_dir: Path, file_records: list[dict[str, Any]]) -> list[FileAnalysis]:
    """Parse files in parallel using a process pool."""
    analyses: list[FileAnalysis] = []
    repo_dir_str = str(repo_dir)

    with ProcessPoolExecutor(max_workers=_MAX_WORKERS) as executor:
        futures = {
            executor.submit(_parse_single_file, repo_dir_str, f["path"], f["language"]): f["path"]
            for f in file_records
        }
        for future in as_completed(futures):
            file_path = futures[future]
            try:
                result = future.result()
                if result is not None:
                    analyses.append(result)
            except BrokenExecutor as error:
                # The pool is dead: every remaining file would be missing from the result.
                raise ParsingFailed(
                    "Parsing stopped because a worker process stopped unexpectedly, "
                    "often for lack of memory. The analysis was not completed."
                ) from error
            except Exception:
                logger.exception("Parallel parse failed for %s", file_path)

    return analyses


async def persist_graph(
    db: AsyncSession,
    snapshot_id: str,
    graph: CodeGraph,
    repo_dir: Path | None = None,
) -> None:
    """
    Persist all symbols and edges from a CodeGraph to the database.

    Also attempts to link edges to symbol IDs for efficient joins.
    If repo_dir is provided, extracts source code snippets for each symbol.
    """
    # Pre-read source files for snippet extraction
    _file_cache: dict[str, list[str]] = {}

    def _get_source(file_path: str, start: int, end: int) -> str:
        """Read source lines for a symbol (cached per file)."""
        if not repo_dir:
            return ""
        if file_path not in _file_cache:
            full = repo_dir / file_path
            try:
                text = full.read_text(encoding="utf-8", errors="replace")
                _file_cache[file_path] = text.splitlines()
            except (OSError, ValueError):
                _file_cache[file_path] = []
        lines = _file_cache[file_path]
        # Limit to 200 lines max per symbol
        s = max(0, start - 1)
        e = min(len(lines), s + 200, end)
        return "\n".join(lines[s:e])

    # Build fq_name -> file_id lookup from existing file records
    fq_to_symbol_id: dict[str, int] = {}

    # Persist symbols
    for sym in graph.symbols.values():
        source_snippet = _get_source(sym.file_path, sym.start_line, sym.end_line)
        db_symbol = Symbol(
            snapshot_id=snapshot_id,
            kind=sym.kind.value,
            name=sym.name,
            fq_name=sym.fq_name,
            file_path=sym.file_path,
            start_line=sym.start_line,
            end_line=sym.end_line,
            namespace=sym.namespace,
            parent_fq_name=sym.parent_fq_name,
            signature=sym.signature,
            modifiers=",".join(sym.modifiers),
            return_type=sym.return_type,
            source_code=source_snippet,
            cyclomatic_complexity=sym.cyclomatic_complexity,
            cognitive_complexity=sym.cognitive_complexity,
        )
        db.add(db_symbol)
        await db.flush()  # get the auto-generated ID
        fq_to_symbol_id[sym.fq_name] = db_symbol.id

    # Persist edges with resolved symbol IDs where possible
    for edge in graph.edges:
        src_id = fq_to_symbol_id.get(edge.source_fq_name)
        tgt_id = fq_to_symbol_id.get(edge.target_fq_name)
        db_edge = Edge(
            snapshot_id=snapshot_id,
            source_symbol_id=src_id,
            target_symbol_id=tgt_id,
            source_fq_name=edge.source_fq_name,
            target_fq_name=edge.target_fq_name,
            edge_type=edge.edge_type.value,
            file_path=edge.file_path,
            line=edge.line,
        )
        db.add(db_edge)

    await db.flush()
    logger.info(
        "Persisted %d symbols and %d edges for snapshot %s",
        len(fq_to_symbol_id),
        len(graph.edges),
        snapshot_id,
    )

    # Persist dependencies
    for dep in getattr(graph, "dependencies", []):
        db.add(
            DependencyModel(
                snapshot_id=snapshot_id,
                name=dep.name,
                version=dep.version,
                ecosystem=dep.ecosystem,
                file_path=dep.file_path,
                is_dev=dep.is_dev,
                is_pinned=dep.is_pinned,
            )
        )
    if graph.dependencies:
        await db.flush()
        logger.info(
            "Persisted %d dependencies for snapshot %s",
            len(graph.dependencies),
            snapshot_id,
        )
