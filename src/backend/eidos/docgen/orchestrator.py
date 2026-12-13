"""
Documentation generation orchestrator.

Fetches all analysis data from the database, generates documents
using the deterministic generator, optionally enriches with LLM,
renders to Markdown, and persists to the database.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from eidos.engine.docs.build import assemble, build_all, build_one
from eidos.engine.docs.models import DocType, GeneratedDocument
from eidos.engine.docs.renderer import render_markdown
from eidos.reasoning.llm_client import LLMClient, StubLLMClient
from eidos.storage.models import Edge, GeneratedDoc, Summary, Symbol

logger = logging.getLogger(__name__)


async def generate_all_docs(
    db: AsyncSession,
    snapshot_id: str,
    *,
    llm: LLMClient | None = None,
) -> list[dict[str, Any]]:
    """
    Generate all document types for a snapshot.

    Returns a list of dicts with doc metadata and generated content.
    """
    # Remove existing docs for this snapshot to avoid duplicates on regeneration
    await db.execute(delete(GeneratedDoc).where(GeneratedDoc.snapshot_id == snapshot_id))

    # Fetch analysis data
    data = await _fetch_analysis_data(db, snapshot_id)

    generated = [await _finalize_doc(db, doc, llm) for doc in build_all(snapshot_id, data)]

    await db.commit()

    logger.info(
        "Generated %d documents for snapshot %s",
        len(generated),
        snapshot_id,
    )
    return generated


async def generate_single_doc(
    db: AsyncSession,
    snapshot_id: str,
    doc_type: DocType,
    scope_id: str = "",
    *,
    llm: LLMClient | None = None,
) -> dict[str, Any]:
    """Generate a single document of a specific type."""
    data = await _fetch_analysis_data(db, snapshot_id)

    doc = build_one(doc_type, snapshot_id, data, scope_id)
    if doc is None:
        if doc_type == DocType.MODULE:
            return {"error": f"Module '{scope_id}' not found."}
        return {"error": f"Unknown doc type: {doc_type}"}

    result = await _finalize_doc(db, doc, llm)
    await db.commit()
    return result


# -------------------------------------------------------------------
# Internal helpers
# -------------------------------------------------------------------


async def _finalize_doc(
    db: AsyncSession,
    doc: GeneratedDocument,
    llm: LLMClient | None,
) -> dict[str, Any]:
    """Render, optionally enrich with LLM, persist, and return."""
    markdown = render_markdown(doc)

    # Optional LLM enrichment
    llm_narrative = ""
    if llm is not None and not isinstance(llm, StubLLMClient):
        llm_narrative = await _llm_narrate(llm, doc, markdown)

    # Persist
    db_doc = GeneratedDoc(
        snapshot_id=doc.snapshot_id,
        doc_type=doc.doc_type.value,
        scope_id=doc.scope_id,
        title=doc.title,
        markdown=markdown,
        llm_narrative=llm_narrative,
        metadata_json=json.dumps(doc.metadata, default=str),
    )
    db.add(db_doc)
    await db.flush()

    return {
        "id": db_doc.id,
        "doc_type": doc.doc_type.value,
        "title": doc.title,
        "scope_id": doc.scope_id,
        "markdown": markdown,
        "llm_narrative": llm_narrative,
    }


async def _llm_narrate(
    llm: LLMClient,
    doc: GeneratedDocument,
    markdown: str,
) -> str:
    """Ask the LLM to narrate/improve the generated doc."""
    system = (
        "You are a technical writer. The user provides auto-generated "
        "documentation from code analysis. Your job is to write a short, "
        "clear narrative summary (2-4 paragraphs) that highlights the "
        "most important points. Do NOT invent facts. Only narrate what "
        "is in the document. Cite symbol names and file paths."
    )
    user_msg = (
        f"Document type: {doc.doc_type.value}\nTitle: {doc.title}\n\nContent:\n{markdown[:3000]}"
    )
    try:
        return str(await llm.chat(system, user_msg))
    except Exception as e:
        logger.warning("LLM narration failed: %s", e)
        return ""


async def _fetch_analysis_data(db: AsyncSession, snapshot_id: str) -> dict[str, Any]:
    """Fetch all data needed for doc generation."""
    # Symbols
    result = await db.execute(select(Symbol).where(Symbol.snapshot_id == snapshot_id))
    symbols = [
        {
            "fq_name": s.fq_name,
            "kind": s.kind,
            "name": s.name,
            "file_path": s.file_path,
            "start_line": s.start_line,
            "end_line": s.end_line,
            "namespace": s.namespace,
            "parent_fq_name": s.parent_fq_name,
            "signature": s.signature,
            "modifiers": s.modifiers,
            "return_type": s.return_type,
        }
        for s in result.scalars().all()
    ]

    # Edges
    result = await db.execute(select(Edge).where(Edge.snapshot_id == snapshot_id))
    edges = [
        {
            "source_fq_name": e.source_fq_name,  # type: ignore[attr-defined]
            "target_fq_name": e.target_fq_name,  # type: ignore[attr-defined]
            "edge_type": e.edge_type,  # type: ignore[attr-defined]
            "file_path": e.file_path,
            "line": e.line,  # type: ignore[attr-defined]
        }
        for e in result.scalars().all()
    ]

    # Summaries
    result = await db.execute(select(Summary).where(Summary.snapshot_id == snapshot_id))
    summaries = [
        {
            "scope_type": s.scope_type,  # type: ignore[attr-defined]
            "scope_id": s.scope_id,  # type: ignore[attr-defined]
            "summary": _safe_json(s.summary_json),  # type: ignore[attr-defined]
        }
        for s in result.scalars().all()
    ]

    return assemble(symbols, edges, summaries)


def _safe_json(text: str) -> dict[str, Any]:
    """Parse JSON safely, returning empty dict[str, Any] on failure."""
    try:
        return json.loads(text)  # type: ignore[no-any-return]
    except (json.JSONDecodeError, TypeError):
        return {}
