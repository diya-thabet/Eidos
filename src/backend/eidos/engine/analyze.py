"""
Analysis: parses source files with the parser for each language and builds one code graph.

Supports parallel parsing via concurrent.futures for large repos.
"""

from __future__ import annotations

import logging
import os
from concurrent.futures import BrokenExecutor, ProcessPoolExecutor, as_completed
from importlib import import_module
from pathlib import Path
from typing import Any

from tree_sitter import Language

from eidos.engine.files import detect_language
from eidos.engine.graph.graph_builder import CodeGraph, build_graph
from eidos.engine.graph.models import FileAnalysis, SymbolInfo, SymbolKind
from eidos.engine.languages.parser_registry import get_parser, supported_languages

logger = logging.getLogger(__name__)

# Number of parallel workers for parsing (default: CPU count, capped at 8)
_MAX_WORKERS = min(int(os.environ.get("EIDOS_PARSE_WORKERS", "0")) or os.cpu_count() or 4, 8)


class ParsingFailed(RuntimeError):
    """Parsing could not finish, so there is no result to trust."""


def _parse_single_file(repo_dir_str: str, file_path: str, language: str) -> FileAnalysis | None:
    """Parse a single file (designed to run in a subprocess)."""
    from eidos.engine.languages.parser_registry import get_parser as _get_parser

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

# language id -> (grammar package, function in it that returns the grammar)
_GRAMMARS: dict[str, tuple[str, str]] = {
    "python": ("tree_sitter_python", "language"),
    "java": ("tree_sitter_java", "language"),
    "csharp": ("tree_sitter_c_sharp", "language"),
    "typescript": ("tree_sitter_typescript", "language_typescript"),
    "tsx": ("tree_sitter_typescript", "language_tsx"),
    "go": ("tree_sitter_go", "language"),
    "rust": ("tree_sitter_rust", "language"),
    "c": ("tree_sitter_c", "language"),
    "cpp": ("tree_sitter_cpp", "language"),
}
# Grammars already loaded
_TS_LANGS: dict[str, Any] = {}


def _get_ts_language(lang: str) -> Any:
    """Get tree-sitter Language for a language id. Cached."""
    if lang not in _TS_LANGS and lang in _GRAMMARS:
        package, factory = _GRAMMARS[lang]
        try:
            _TS_LANGS[lang] = Language(getattr(import_module(package), factory)())
        except Exception:
            return None
    return _TS_LANGS.get(lang)


def _find_func_nodes(node: Any, results: list[Any]) -> None:
    """Collect all function/method AST nodes in the tree."""
    if node.type in _FUNC_NODE_TYPES:
        results.append(node)
    for child in node.children:
        _find_func_nodes(child, results)


def _function_nodes(path: Path, language: str) -> list[Any]:
    """The function and method nodes of a file; none if it cannot be read or parsed."""
    from tree_sitter import Parser as TSParser

    grammar = _get_ts_language(language)
    if grammar is None or not path.exists():
        return []
    try:
        source = path.read_bytes()
    except Exception:
        return []
    nodes: list[Any] = []
    _find_func_nodes(TSParser(grammar).parse(source).root_node, nodes)
    return nodes


def _is_node_of(node: Any, symbol: SymbolInfo) -> bool:
    """Does this syntax node span the lines of this symbol? A couple of lines of slack."""
    start: int = node.start_point[0] + 1  # 0-indexed -> 1-indexed
    if start == symbol.start_line:
        return True
    end: int = node.end_point[0] + 1
    return abs(start - symbol.start_line) <= 2 and abs(end - symbol.end_line) <= 2


def _measure(symbol: SymbolInfo, node: Any) -> None:
    from eidos.engine.graph.clone_detection import structural_fingerprint
    from eidos.engine.rules.complexity import cognitive_complexity, cyclomatic_complexity

    symbol.cyclomatic_complexity = cyclomatic_complexity(node)
    symbol.cognitive_complexity = cognitive_complexity(node, symbol.name)
    # Structural fingerprint for clone detection
    symbol.structural_fingerprint = structural_fingerprint(node)


def _enrich_complexity(
    repo_dir: Path,
    analyses: list[FileAnalysis],
    file_records: list[dict[str, Any]],
) -> None:
    """Compute complexity metrics for every function in every file."""
    path_to_lang: dict[str, str] = {f["path"]: f["language"] for f in file_records}

    for analysis in analyses:
        symbols = [
            s for s in analysis.symbols if s.kind in (SymbolKind.METHOD, SymbolKind.CONSTRUCTOR)
        ]
        if not symbols:
            continue
        language = path_to_lang.get(analysis.path, "")
        nodes = _function_nodes(repo_dir / analysis.path, language)
        for symbol in symbols:
            node = next((n for n in nodes if _is_node_of(n, symbol)), None)
            if node is not None:
                _measure(symbol, node)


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
    from eidos.engine.dependency_parser import scan_dependencies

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


def analyze_sources(sources: dict[str, bytes]) -> CodeGraph:
    """The graph of file contents held in memory, such as an earlier version of some files."""
    analyses: list[FileAnalysis] = []
    for path, source in sources.items():
        parser = get_parser(detect_language(path) or "")
        if parser is None:
            continue
        try:
            analyses.append(parser.parse_file(source, path))
        except Exception:
            logger.exception("Failed to parse %s", path)
    return build_graph(analyses)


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
