"""
API endpoints for cross-entity search and snapshot comparison.

Provides:
- Full-text search across symbols, summaries, and generated docs
- Snapshot diff: what changed between two snapshots (new/removed/modified symbols)
- Export: download analysis results as JSON
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import case, func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from eidos.api.dependencies import verify_snapshot
from eidos.auth.scopes import require_scope
from eidos.storage.database import get_db
from eidos.storage.models import (
    Edge,
    GeneratedDoc,
    RepoSnapshot,
    Summary,
    Symbol,
)
from eidos.storage.schemas import PaginatedResponse

router = APIRouter(dependencies=[Depends(require_scope("read:analysis"))])


# ---------------------------------------------------------------------------
# Search schemas
# ---------------------------------------------------------------------------


class SearchHit(BaseModel):
    """A single search result."""

    entity_type: str  # symbol | summary | doc
    entity_id: str
    title: str
    snippet: str
    file_path: str = ""
    score: float = 1.0
    metadata: dict[str, Any] = {}


# ---------------------------------------------------------------------------
# Snapshot diff schemas
# ---------------------------------------------------------------------------


class SymbolDiff(BaseModel):
    fq_name: str
    kind: str
    file_path: str
    change: str  # added | removed | modified


class SnapshotDiffResponse(BaseModel):
    base_snapshot_id: str
    head_snapshot_id: str
    added: list[SymbolDiff]
    removed: list[SymbolDiff]
    modified: list[SymbolDiff]
    summary: dict[str, int]  # counts


# ---------------------------------------------------------------------------
# Export schema
# ---------------------------------------------------------------------------


class ExportResponse(BaseModel):
    snapshot_id: str
    symbols: list[dict[str, Any]]
    edges: list[dict[str, Any]]
    summaries: list[dict[str, Any]]
    docs: list[dict[str, Any]]
    metadata: dict[str, Any]


# ---------------------------------------------------------------------------
# Search endpoint
# ---------------------------------------------------------------------------


@router.get(
    "/{repo_id}/snapshots/{snapshot_id}/search",
    response_model=PaginatedResponse,
    summary="Search across symbols, summaries, and documents",
)
async def search(
    repo_id: str,
    snapshot_id: str,
    q: str = Query(..., min_length=1, max_length=500, description="Search query"),
    entity_type: str | None = Query(None, description="Filter: symbol, summary, doc"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    _snap: RepoSnapshot = Depends(verify_snapshot),
) -> Any:
    """
    Full-text search across all indexed entities in a snapshot.

    Searches symbol names/fq_names, summary content, and generated
    document titles/markdown.  Results are ranked by relevance.
    """

    # the page can lie anywhere in the merged list, so each kind gives its best `offset + limit`
    query = _Query(snapshot_id, q, offset + limit)
    hits: list[SearchHit] = []
    total = 0
    for kind, searcher in _SEARCHERS.items():
        if entity_type in (None, kind):
            total += await _count(db, query, searcher)
            hits.extend(await searcher.find(db, query))

    hits.sort(key=lambda h: h.score, reverse=True)
    return _page(hits[offset : offset + limit], total, limit, offset)


def _page(hits: list[SearchHit], total: int, limit: int, offset: int) -> PaginatedResponse[Any]:
    return PaginatedResponse(
        items=[h.model_dump() for h in hits],
        total=total,
        limit=limit,
        offset=offset,
        has_more=(offset + limit < total),
    )


@dataclass(frozen=True)
class _Query:
    """What to look for, where, and how many of each kind are wanted."""

    snapshot_id: str
    text: str
    wanted: int


@dataclass(frozen=True)
class _Searcher:
    """How one kind of thing is matched, ranked and shown."""

    table: Any
    columns: tuple[Any, ...]
    score: Any  # the query's text -> SQL for the score the hit will have
    hit: Any  # (row, text) -> SearchHit

    async def find(self, db: AsyncSession, query: _Query) -> list[SearchHit]:
        """The best `query.wanted` matches."""
        stmt = (
            select(self.table)
            .where(*_where(query, self))
            .order_by(self.score(query.text).desc(), self.table.id)
            .limit(query.wanted)
        )
        return [self.hit(row, query.text) for row in await db.scalars(stmt)]


def _where(query: _Query, searcher: _Searcher) -> tuple[Any, Any]:
    """This snapshot's rows that mention the text; `%` and `_` in it are ordinary characters."""
    mentions = or_(*(c.icontains(query.text, autoescape=True) for c in searcher.columns))
    return searcher.table.snapshot_id == query.snapshot_id, mentions


async def _count(db: AsyncSession, query: _Query, searcher: _Searcher) -> int:
    stmt = select(func.count()).select_from(searcher.table).where(*_where(query, searcher))
    return int(await db.scalar(stmt) or 0)


def _is(column: Any, text: str) -> Any:
    return func.lower(column) == text.lower()


def _has(column: Any, text: str) -> Any:
    return column.icontains(text, autoescape=True)


def _symbol_score(text: str) -> Any:
    """`_score_symbol` in SQL, so that the best ones are fetched first."""
    return (
        case((_is(Symbol.name, text), 10.0), (_has(Symbol.name, text), 5.0), else_=0.0)
        + case((_has(Symbol.fq_name, text), 3.0), else_=0.0)
        + case((_has(Symbol.namespace, text), 1.0), else_=0.0)
    )


def _text_score(column: Any) -> Any:
    """`_score_text` of one column, in SQL."""
    return lambda text: case((_is(column, text), 10.0), (_has(column, text), 5.0), else_=0.1)


def _symbol_hit(found: Any, score: float) -> SearchHit:
    """`found` is a stored symbol, or a full-text result row with the same fields."""
    return SearchHit(
        entity_type="symbol",
        entity_id=found.fq_name,
        title=f"{found.kind}: {found.fq_name}",
        snippet=found.signature or f"{found.kind} {found.name}",
        file_path=found.file_path,
        score=score,
        metadata={
            "kind": found.kind,
            "start_line": found.start_line,
            "end_line": found.end_line,
        },
    )


def _found_symbol(symbol: Any, text: str) -> SearchHit:
    return _symbol_hit(symbol, _score_symbol(symbol, text))


def _parsed(summary_json: str) -> dict[str, Any]:
    """The stored summary, or nothing if it cannot be read."""
    try:
        parsed: dict[str, Any] = json.loads(summary_json)
    except (json.JSONDecodeError, TypeError):
        return {}
    return parsed


def _summary_hit(summ: Any, text: str) -> SearchHit:
    return SearchHit(
        entity_type="summary",
        entity_id=f"{summ.scope_type}/{summ.scope_id}",
        title=f"{summ.scope_type} summary: {summ.scope_id}",
        snippet=_parsed(summ.summary_json).get("purpose", "")[:200],
        score=_score_text(summ.scope_id, text),
        metadata={"scope_type": summ.scope_type},
    )


def _doc_hit(doc: Any, text: str) -> SearchHit:
    return SearchHit(
        entity_type="doc",
        entity_id=str(doc.id),
        title=doc.title,
        snippet=doc.markdown[:200] if doc.markdown else "",
        score=_score_text(doc.title, text),
        metadata={"doc_type": doc.doc_type, "scope_id": doc.scope_id},
    )


_SEARCHERS = {
    "symbol": _Searcher(
        Symbol,
        (Symbol.name, Symbol.fq_name, Symbol.file_path, Symbol.namespace),
        _symbol_score,
        _found_symbol,
    ),
    "summary": _Searcher(
        Summary,
        (Summary.scope_id, Summary.summary_json),
        _text_score(Summary.scope_id),
        _summary_hit,
    ),
    "doc": _Searcher(
        GeneratedDoc,
        (GeneratedDoc.title, GeneratedDoc.markdown, GeneratedDoc.scope_id),
        _text_score(GeneratedDoc.title),
        _doc_hit,
    ),
}


# ---------------------------------------------------------------------------
# Snapshot comparison endpoint
# ---------------------------------------------------------------------------


@router.get(
    "/{repo_id}/snapshots/{snapshot_id}/diff/{other_snapshot_id}",
    response_model=SnapshotDiffResponse,
    summary="Compare two snapshots (symbol-level diff)",
)
async def compare_snapshots(
    repo_id: str,
    snapshot_id: str,
    other_snapshot_id: str,
    db: AsyncSession = Depends(get_db),
    _snap: RepoSnapshot = Depends(verify_snapshot),
) -> Any:
    """
    Compare symbols between two snapshots of the same repo.

    Returns lists of added, removed, and modified symbols.
    A symbol is considered modified if it exists in both snapshots
    but its signature, line range, or file path changed.
    """
    # Also verify the other snapshot exists in this repo
    other_result = await db.execute(
        select(RepoSnapshot).where(
            RepoSnapshot.id == other_snapshot_id,
            RepoSnapshot.repo_id == repo_id,
        )
    )
    if other_result.scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail="Snapshot not found")

    # Fetch symbols for both snapshots
    base_syms = await _get_symbol_map(db, snapshot_id)
    head_syms = await _get_symbol_map(db, other_snapshot_id)

    base_keys = set(base_syms.keys())
    head_keys = set(head_syms.keys())
    added = _changes(head_keys - base_keys, head_syms, "added")
    removed = _changes(base_keys - head_keys, base_syms, "removed")
    # everything but the kind counts: signature, line range and file
    edited = {
        fq
        for fq in base_keys & head_keys
        if _without_kind(base_syms[fq]) != _without_kind(head_syms[fq])
    }
    modified = _changes(edited, head_syms, "modified")

    return SnapshotDiffResponse(
        base_snapshot_id=snapshot_id,
        head_snapshot_id=other_snapshot_id,
        added=added,
        removed=removed,
        modified=modified,
        summary={
            "added": len(added),
            "removed": len(removed),
            "modified": len(modified),
            "unchanged": len(base_keys & head_keys) - len(modified),
        },
    )


def _changes(names: set[str], symbols: dict[str, dict[str, Any]], change: str) -> list[SymbolDiff]:
    return [
        SymbolDiff(
            fq_name=fq,
            kind=symbols[fq]["kind"],
            file_path=symbols[fq]["file_path"],
            change=change,
        )
        for fq in sorted(names)
    ]


def _without_kind(symbol: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in symbol.items() if key != "kind"}


# ---------------------------------------------------------------------------
# Export endpoint
# ---------------------------------------------------------------------------


@router.get(
    "/{repo_id}/snapshots/{snapshot_id}/export",
    response_model=ExportResponse,
    summary="Export full snapshot analysis as JSON",
)
async def export_snapshot(
    repo_id: str,
    snapshot_id: str,
    db: AsyncSession = Depends(get_db),
    _snap: RepoSnapshot = Depends(verify_snapshot),
) -> Any:
    """
    Export all analysis results for a snapshot in a single JSON payload.

    Includes symbols, edges, summaries, and generated documents.
    Useful for offline analysis, CI/CD pipelines, and integrations.
    """
    symbols = await _export_symbols(db, snapshot_id)
    edges = await _export_edges(db, snapshot_id)
    summaries = await _export_summaries(db, snapshot_id)
    docs = await _export_docs(db, snapshot_id)

    return ExportResponse(
        snapshot_id=snapshot_id,
        symbols=symbols,
        edges=edges,
        summaries=summaries,
        docs=docs,
        metadata={
            "commit_sha": _snap.commit_sha or "",
            "file_count": _snap.file_count,
            "symbol_count": len(symbols),
            "edge_count": len(edges),
            "summary_count": len(summaries),
            "doc_count": len(docs),
        },
    )


_SYMBOL_TEXT = ("namespace", "parent_fq_name", "signature", "modifiers", "return_type")


async def _all_of(db: AsyncSession, stmt: Any) -> list[Any]:
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def _export_symbols(db: AsyncSession, snapshot_id: str) -> list[dict[str, Any]]:
    stmt = select(Symbol).where(Symbol.snapshot_id == snapshot_id).order_by(Symbol.file_path)
    always = ("fq_name", "name", "kind", "file_path", "start_line", "end_line")
    return [
        {
            **{field: getattr(s, field) for field in always},
            **{field: getattr(s, field) or "" for field in _SYMBOL_TEXT},
        }
        for s in await _all_of(db, stmt)
    ]


async def _export_edges(db: AsyncSession, snapshot_id: str) -> list[dict[str, Any]]:
    stmt = select(Edge).where(Edge.snapshot_id == snapshot_id)
    return [
        {
            "source_fq_name": e.source_fq_name,
            "target_fq_name": e.target_fq_name,
            "edge_type": e.edge_type,
            "file_path": e.file_path or "",
            "line": e.line or 0,
        }
        for e in await _all_of(db, stmt)
    ]


async def _export_summaries(db: AsyncSession, snapshot_id: str) -> list[dict[str, Any]]:
    stmt = select(Summary).where(Summary.snapshot_id == snapshot_id)
    return [
        {"scope_type": s.scope_type, "scope_id": s.scope_id, "summary": _parsed(s.summary_json)}
        for s in await _all_of(db, stmt)
    ]


async def _export_docs(db: AsyncSession, snapshot_id: str) -> list[dict[str, Any]]:
    stmt = select(GeneratedDoc).where(GeneratedDoc.snapshot_id == snapshot_id)
    return [
        {
            "doc_type": d.doc_type,
            "title": d.title,
            "scope_id": d.scope_id,
            "markdown": d.markdown,
        }
        for d in await _all_of(db, stmt)
    ]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _score_symbol(symbol: Symbol, query: str) -> float:
    """Simple relevance scoring for symbol search."""
    q = query.lower()
    score = 0.0
    if q == symbol.name.lower():
        score += 10.0
    elif q in symbol.name.lower():
        score += 5.0
    if q in (symbol.fq_name or "").lower():
        score += 3.0
    if q in (symbol.namespace or "").lower():
        score += 1.0
    return max(score, 0.1)


async def _get_symbol_map(db: AsyncSession, snapshot_id: str) -> dict[str, dict[str, Any]]:
    """Build a fq_name -> symbol dict for comparison."""
    result = await db.execute(select(Symbol).where(Symbol.snapshot_id == snapshot_id))
    return {
        s.fq_name: {
            "kind": s.kind,
            "file_path": s.file_path,
            "start_line": s.start_line,
            "end_line": s.end_line,
            "signature": s.signature or "",
        }
        for s in result.scalars().all()
    }


def _score_text(text: str, query: str) -> float:
    """Simple relevance scoring for text search."""
    q = query.lower()
    t = text.lower()
    if q == t:
        return 10.0
    if q in t:
        return 5.0
    return 0.1


# ---------------------------------------------------------------------------
# PostgreSQL full-text search
# ---------------------------------------------------------------------------


@router.get(
    "/{repo_id}/snapshots/{snapshot_id}/fulltext",
    response_model=PaginatedResponse,
    summary="PostgreSQL full-text search (ranked by ts_rank)",
    description=("Uses PostgreSQL tsvector/tsquery for fast ranked search."),
)
async def fulltext_search(
    repo_id: str,
    snapshot_id: str,
    q: str = Query(..., min_length=1, max_length=500),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    _snap: RepoSnapshot = Depends(verify_snapshot),
) -> Any:
    """Full-text search, ranked by PostgreSQL."""

    query = {"sid": snapshot_id, "query": q, "lim": limit, "off": offset}
    total = int(await db.scalar(text(f"SELECT count(*) {_MATCHES}"), query) or 0)
    rows = await db.execute(text(_RANKED), query)
    hits = [_symbol_hit(row, float(row.rank)) for row in rows.fetchall()]
    return _page(hits, total, limit, offset)


_DOCUMENT = (
    "to_tsvector('english', coalesce(fq_name,'') || ' ' || "
    "coalesce(name,'') || ' ' || coalesce(signature,''))"
)
# plainto_tsquery takes any text safely
_MATCHES = (
    f"FROM symbols WHERE snapshot_id = :sid AND {_DOCUMENT} @@ plainto_tsquery('english', :query)"
)
_RANKED = (
    "SELECT fq_name, name, kind, file_path, start_line, end_line, signature, "
    f"ts_rank({_DOCUMENT}, plainto_tsquery('english', :query)) AS rank "
    f"{_MATCHES} ORDER BY rank DESC, id LIMIT :lim OFFSET :off"
)
