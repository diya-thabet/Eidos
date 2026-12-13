"""
API endpoints for static analysis results.

Provides access to symbols, edges, call graph neighborhoods,
entry points, metrics, modules, and code health checks for a given snapshot.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from eidos.api.dependencies import verify_snapshot
from eidos.auth.scopes import require_scope
from eidos.storage.database import get_db
from eidos.storage.models import Edge, RepoSnapshot, Symbol
from eidos.storage.schemas import (
    AnalysisOverview,
    EdgeOut,
    GraphNeighborhood,
    PaginatedResponse,
    SymbolOut,
)

router = APIRouter(dependencies=[Depends(require_scope("read:analysis"))])


@router.get(
    "/{repo_id}/snapshots/{snapshot_id}/symbols",
    response_model=PaginatedResponse,
    summary="List symbols in a snapshot",
)
async def list_symbols(
    repo_id: str,
    snapshot_id: str,
    kind: str | None = Query(None, description="Filter by symbol kind (class, method, etc.)"),
    file_path: str | None = Query(None, description="Filter by file path"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    _snap: RepoSnapshot = Depends(verify_snapshot),
) -> Any:
    base = select(Symbol).where(Symbol.snapshot_id == snapshot_id)
    if kind:
        base = base.where(Symbol.kind == kind)
    if file_path:
        base = base.where(Symbol.file_path == file_path)

    total_result = await db.execute(select(func.count()).select_from(base.subquery()))
    total = total_result.scalar() or 0

    stmt = base.order_by(Symbol.file_path, Symbol.start_line).offset(offset).limit(limit)
    result = await db.execute(stmt)
    items = [SymbolOut.model_validate(s) for s in result.scalars().all()]
    return PaginatedResponse(
        items=items, total=total, limit=limit, offset=offset, has_more=(offset + limit < total)
    )


@router.get(
    "/{repo_id}/snapshots/{snapshot_id}/symbols/{fq_name:path}",
    response_model=SymbolOut,
    summary="Get a specific symbol by fully-qualified name",
)
async def get_symbol(
    repo_id: str,
    snapshot_id: str,
    fq_name: str,
    db: AsyncSession = Depends(get_db),
    _snap: RepoSnapshot = Depends(verify_snapshot),
) -> Any:
    result = await db.execute(
        select(Symbol).where(Symbol.snapshot_id == snapshot_id, Symbol.fq_name == fq_name)
    )
    sym = result.scalar_one_or_none()
    if sym is None:
        raise HTTPException(status_code=404, detail=f"Symbol not found: {fq_name}")
    return sym


@router.get(
    "/{repo_id}/snapshots/{snapshot_id}/edges",
    response_model=PaginatedResponse,
    summary="List edges in a snapshot",
)
async def list_edges(
    repo_id: str,
    snapshot_id: str,
    edge_type: str | None = Query(None, description="Filter by edge type (calls, inherits, etc.)"),
    source: str | None = Query(None, description="Filter by source symbol fq_name"),
    target: str | None = Query(None, description="Filter by target symbol fq_name"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    _snap: RepoSnapshot = Depends(verify_snapshot),
) -> Any:
    base = select(Edge).where(Edge.snapshot_id == snapshot_id)
    if edge_type:
        base = base.where(Edge.edge_type == edge_type)
    if source:
        base = base.where(Edge.source_fq_name == source)
    if target:
        base = base.where(Edge.target_fq_name == target)

    total_result = await db.execute(select(func.count()).select_from(base.subquery()))
    total = total_result.scalar() or 0

    stmt = base.offset(offset).limit(limit)
    result = await db.execute(stmt)
    items = [EdgeOut.model_validate(e) for e in result.scalars().all()]
    return PaginatedResponse(
        items=items, total=total, limit=limit, offset=offset, has_more=(offset + limit < total)
    )


@router.get(
    "/{repo_id}/snapshots/{snapshot_id}/graph/{fq_name:path}",
    response_model=GraphNeighborhood,
    summary="Get call graph neighborhood for a symbol",
)
async def get_graph_neighborhood(
    repo_id: str,
    snapshot_id: str,
    fq_name: str,
    db: AsyncSession = Depends(get_db),
    _snap: RepoSnapshot = Depends(verify_snapshot),
) -> Any:

    # Get the symbol itself
    result = await db.execute(
        select(Symbol).where(Symbol.snapshot_id == snapshot_id, Symbol.fq_name == fq_name)
    )
    sym = result.scalar_one_or_none()
    if sym is None:
        raise HTTPException(status_code=404, detail=f"Symbol not found: {fq_name}")

    # Get callers (edges where target = this symbol)
    callers = await _resolve_edge_symbols(
        db, snapshot_id, Edge.target_fq_name, fq_name, Edge.source_fq_name
    )
    # Get callees (edges where source = this symbol)
    callees = await _resolve_edge_symbols(
        db, snapshot_id, Edge.source_fq_name, fq_name, Edge.target_fq_name
    )
    # Get children (containment edges)
    children = await _resolve_edge_symbols(
        db, snapshot_id, Edge.source_fq_name, fq_name, Edge.target_fq_name, edge_type="contains"
    )

    return GraphNeighborhood(
        symbol=sym,  # type: ignore[arg-type]
        callers=callers,  # type: ignore[arg-type]
        callees=callees,  # type: ignore[arg-type]
        children=children,  # type: ignore[arg-type]
    )


@router.get(
    "/{repo_id}/snapshots/{snapshot_id}/overview",
    response_model=AnalysisOverview,
    summary="Get analysis overview for a snapshot",
)
async def get_analysis_overview(
    repo_id: str,
    snapshot_id: str,
    db: AsyncSession = Depends(get_db),
    _snap: RepoSnapshot = Depends(verify_snapshot),
) -> Any:

    # Count symbols by kind
    result = await db.execute(
        select(Symbol.kind, func.count())
        .where(Symbol.snapshot_id == snapshot_id)
        .group_by(Symbol.kind)
    )
    kind_counts = {row[0]: row[1] for row in result.all()}
    total_symbols = sum(kind_counts.values())

    # Count edges
    result = await db.execute(select(func.count()).where(Edge.snapshot_id == snapshot_id))
    total_edges = int(result.scalar() or 0)

    # Count distinct namespaces as modules
    result = await db.execute(
        select(func.count(func.distinct(Symbol.namespace))).where(
            Symbol.snapshot_id == snapshot_id, Symbol.namespace != ""
        )
    )
    total_modules = int(result.scalar() or 0)

    return AnalysisOverview(
        snapshot_id=snapshot_id,
        total_symbols=total_symbols,
        total_edges=total_edges,
        total_modules=total_modules,
        symbols_by_kind=kind_counts,
        entry_points=[],  # Populated by the analysis task, queried separately
        hotspots=[],  # Same
    )


# ---------------------------------------------------------------------------
# Code Health
# ---------------------------------------------------------------------------


class HealthCheckRequest(BaseModel):
    """Request body for code health analysis."""

    categories: list[str] = []
    disabled_rules: list[str] = []
    max_method_lines: int = 30
    max_class_lines: int = 300
    max_parameters: int = 5
    max_fan_out: int = 10
    max_fan_in: int = 15
    max_children: int = 20
    max_inheritance_depth: int = 4
    max_god_class_methods: int = 15
    use_llm: bool = False


@router.get(
    "/{repo_id}/snapshots/{snapshot_id}/health/rules",
    summary="List all available code health rules",
)
async def list_health_rules() -> Any:
    from eidos.engine.rules.code_health import HealthConfig

    return HealthConfig.all_rules()


@router.post(
    "/{repo_id}/snapshots/{snapshot_id}/health",
    summary="Run code health analysis on a snapshot",
)
async def run_health_analysis(
    repo_id: str,
    snapshot_id: str,
    body: HealthCheckRequest | None = None,
    db: AsyncSession = Depends(get_db),
    _snap: RepoSnapshot = Depends(verify_snapshot),
) -> Any:

    from eidos.engine.graph.graph_builder import CodeGraph
    from eidos.engine.graph.models import EdgeInfo, EdgeType, SymbolInfo, SymbolKind
    from eidos.engine.rules.code_health import (
        HealthConfig,
        run_health_check,
        run_llm_health_analysis,
    )

    # Rebuild graph from DB
    graph = CodeGraph()

    sym_result = await db.execute(select(Symbol).where(Symbol.snapshot_id == snapshot_id))
    for s in sym_result.scalars().all():
        si = SymbolInfo(
            name=s.name,
            kind=SymbolKind(s.kind),
            fq_name=s.fq_name,
            file_path=s.file_path,
            start_line=s.start_line,
            end_line=s.end_line,
            namespace=s.namespace or "",
            parent_fq_name=s.parent_fq_name,
            signature=s.signature or "",
            modifiers=s.modifiers.split(",") if s.modifiers else [],
            return_type=s.return_type or "",
        )
        graph.symbols[si.fq_name] = si

    edge_result = await db.execute(select(Edge).where(Edge.snapshot_id == snapshot_id))
    for e in edge_result.scalars().all():
        graph.edges.append(
            EdgeInfo(
                source_fq_name=e.source_fq_name,
                target_fq_name=e.target_fq_name,
                edge_type=EdgeType(e.edge_type),
                file_path=e.file_path or "",
                line=e.line or 0,
            )
        )

    graph.finalize()

    # Build config from request
    if body:
        config = HealthConfig(
            categories=body.categories,
            disabled_rules=body.disabled_rules,
            max_method_lines=body.max_method_lines,
            max_class_lines=body.max_class_lines,
            max_parameters=body.max_parameters,
            max_fan_out=body.max_fan_out,
            max_fan_in=body.max_fan_in,
            max_children=body.max_children,
            max_inheritance_depth=body.max_inheritance_depth,
            max_god_class_methods=body.max_god_class_methods,
            use_llm=body.use_llm,
        )
    else:
        config = HealthConfig()

    report = run_health_check(graph, config)

    # Optional LLM enrichment
    if config.use_llm:
        from eidos.core.config import settings
        from eidos.reasoning.llm_client import LLMConfig, OpenAICompatibleClient

        if settings.llm_base_url:
            llm = OpenAICompatibleClient(
                LLMConfig(
                    base_url=settings.llm_base_url,
                    api_key=settings.llm_api_key,
                    model=settings.llm_model,
                    temperature=settings.llm_temperature,
                    max_tokens=settings.llm_max_tokens,
                    timeout=settings.llm_timeout,
                )
            )
            report.llm_insights = await run_llm_health_analysis(graph, report, llm)

    return report.to_dict()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _resolve_edge_symbols(  # type: ignore[no-untyped-def]
    db: AsyncSession,
    snapshot_id: str,
    filter_col,
    filter_val: str,
    resolve_col,
    edge_type: str = "calls",
) -> list[Symbol]:
    """Find symbols connected via edges of a given type."""
    edge_result = await db.execute(
        select(resolve_col)
        .where(
            Edge.snapshot_id == snapshot_id,
            filter_col == filter_val,
            Edge.edge_type == edge_type,
        )
        .distinct()
    )
    fq_names = [row[0] for row in edge_result.all()]
    if not fq_names:
        return []
    result = await db.execute(
        select(Symbol).where(
            Symbol.snapshot_id == snapshot_id,
            Symbol.fq_name.in_(fq_names),
        )
    )
    return list(result.scalars().all())


# ------------------------------------------------------------------
# Complexity metrics
# ------------------------------------------------------------------


class ComplexityItem(BaseModel):
    fq_name: str
    name: str
    kind: str
    file_path: str
    start_line: int
    end_line: int
    lines: int
    cyclomatic_complexity: int
    cognitive_complexity: int


class ComplexityMetrics(BaseModel):
    snapshot_id: str
    total_functions: int
    avg_cyclomatic: float
    avg_cognitive: float
    max_cyclomatic: ComplexityItem | None
    max_cognitive: ComplexityItem | None
    high_cyclomatic_count: int
    high_cognitive_count: int
    items: list[ComplexityItem]


@router.get(
    "/{repo_id}/snapshots/{snapshot_id}/complexity",
    response_model=ComplexityMetrics,
    summary="Get complexity metrics for all functions",
)
async def get_complexity_metrics(
    repo_id: str,
    snapshot_id: str,
    min_cc: int = Query(0, ge=0, description="Minimum cyclomatic complexity to include"),
    db: AsyncSession = Depends(get_db),
    _snapshot: RepoSnapshot = Depends(verify_snapshot),
) -> ComplexityMetrics:
    """Return cyclomatic and cognitive complexity per function/method."""
    result = await db.execute(
        select(Symbol)
        .where(
            Symbol.snapshot_id == snapshot_id,
            Symbol.kind.in_(["method", "constructor"]),
        )
        .order_by(Symbol.cyclomatic_complexity.desc())
    )
    symbols = list(result.scalars().all())

    items = []
    for s in symbols:
        cc = s.cyclomatic_complexity or 0
        cog = s.cognitive_complexity or 0
        if cc < min_cc:
            continue
        items.append(
            ComplexityItem(
                fq_name=s.fq_name,
                name=s.name,
                kind=s.kind,
                file_path=s.file_path,
                start_line=s.start_line,
                end_line=s.end_line,
                lines=s.end_line - s.start_line + 1,
                cyclomatic_complexity=cc,
                cognitive_complexity=cog,
            )
        )

    total = len(items)
    avg_cc = sum(i.cyclomatic_complexity for i in items) / total if total else 0
    avg_cog = sum(i.cognitive_complexity for i in items) / total if total else 0
    max_cc = max(items, key=lambda i: i.cyclomatic_complexity) if items else None
    max_cog = max(items, key=lambda i: i.cognitive_complexity) if items else None

    return ComplexityMetrics(
        snapshot_id=snapshot_id,
        total_functions=total,
        avg_cyclomatic=round(avg_cc, 2),
        avg_cognitive=round(avg_cog, 2),
        max_cyclomatic=max_cc,
        max_cognitive=max_cog,
        high_cyclomatic_count=sum(1 for i in items if i.cyclomatic_complexity > 15),
        high_cognitive_count=sum(1 for i in items if i.cognitive_complexity > 20),
        items=items,
    )
