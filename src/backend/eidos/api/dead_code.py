"""API endpoint for dead code analysis."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from eidos.analysis.loading import load_graph
from eidos.api.dependencies import verify_snapshot
from eidos.auth.scopes import require_scope
from eidos.engine.graph.dead_code import analyze_dead_code
from eidos.storage.database import get_db
from eidos.storage.models import RepoSnapshot

router = APIRouter(dependencies=[Depends(require_scope("read:analysis"))])


class DeadSymbolOut(BaseModel):
    fq_name: str
    name: str
    kind: str
    file_path: str
    start_line: int
    end_line: int


class DeadModuleOut(BaseModel):
    module: str
    file_count: int
    symbol_count: int
    files: list[str]


class DeadImportOut(BaseModel):
    source_file: str
    target: str
    line: int


class DeadCodeResponse(BaseModel):
    snapshot_id: str
    total_symbols: int
    reachable_count: int
    unreachable_count: int
    entry_point_count: int
    unreachable_functions: list[DeadSymbolOut]
    unreachable_classes: list[DeadSymbolOut]
    unreachable_modules: list[DeadModuleOut]
    dead_imports: list[DeadImportOut]


@router.get(
    "/{repo_id}/snapshots/{snapshot_id}/dead-code",
    response_model=DeadCodeResponse,
    summary="Detect dead code via graph reachability",
)
async def get_dead_code(
    repo_id: str,
    snapshot_id: str,
    db: AsyncSession = Depends(get_db),
    _snapshot: RepoSnapshot = Depends(verify_snapshot),
) -> DeadCodeResponse:
    """BFS from entry points to find unreachable symbols."""
    # Rebuild a lightweight CodeGraph from DB
    graph = await load_graph(db, snapshot_id)
    report = analyze_dead_code(graph)

    return DeadCodeResponse(
        snapshot_id=snapshot_id,
        total_symbols=report.total_symbols,
        reachable_count=report.reachable_count,
        unreachable_count=report.unreachable_count,
        entry_point_count=report.entry_point_count,
        unreachable_functions=[
            DeadSymbolOut(
                fq_name=s.fq_name,
                name=s.name,
                kind=s.kind,
                file_path=s.file_path,
                start_line=s.start_line,
                end_line=s.end_line,
            )
            for s in report.unreachable_functions
        ],
        unreachable_classes=[
            DeadSymbolOut(
                fq_name=s.fq_name,
                name=s.name,
                kind=s.kind,
                file_path=s.file_path,
                start_line=s.start_line,
                end_line=s.end_line,
            )
            for s in report.unreachable_classes
        ],
        unreachable_modules=[
            DeadModuleOut(
                module=m.module,
                file_count=m.file_count,
                symbol_count=m.symbol_count,
                files=m.files,
            )
            for m in report.unreachable_modules
        ],
        dead_imports=[
            DeadImportOut(
                source_file=i.source_file,
                target=i.target,
                line=i.line,
            )
            for i in report.dead_imports
        ],
    )
