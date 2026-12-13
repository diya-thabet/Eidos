"""
Review of a diff for the server: load what is stored about a snapshot, run the engine's review, and
optionally add a model's summary.
"""

from __future__ import annotations

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from eidos.engine.review.models import (
    ChangedSymbol,
    ImpactedSymbol,
    ReviewFinding,
    ReviewReport,
)
from eidos.engine.review.review import review
from eidos.reasoning.llm_client import LLMClient, StubLLMClient
from eidos.reviews.index import load_index

logger = logging.getLogger(__name__)


async def review_diff(
    db: AsyncSession,
    snapshot_id: str,
    diff_text: str,
    *,
    llm: LLMClient | None = None,
    max_hops: int = 3,
) -> ReviewReport:
    """
    Run the full review pipeline on a unified diff.

    Args:
        db: Database session.
        snapshot_id: The snapshot to look up symbols/edges against.
        diff_text: Raw unified diff text.
        llm: Optional LLM client for summary generation.
        max_hops: Maximum call-graph traversal depth.

    Returns:
        A complete ReviewReport.
    """
    report = review(diff_text, await load_index(db, snapshot_id), max_hops=max_hops)
    report.snapshot_id = snapshot_id

    if llm is not None and not isinstance(llm, StubLLMClient) and report.files_changed:
        report.llm_summary = await _generate_llm_summary(
            llm,
            report.diff_summary,
            report.findings,
            report.changed_symbols,
            report.impacted_symbols,
        )

    logger.info(
        "Review complete: %d files, %d changed symbols, %d findings, %d impacted, risk=%d/%s",
        len(report.files_changed),
        len(report.changed_symbols),
        len(report.findings),
        len(report.impacted_symbols),
        report.risk_score,
        report.risk_level,
    )
    return report


async def _generate_llm_summary(
    llm: LLMClient,
    diff_summary: str,
    findings: list[ReviewFinding],
    changed: list[ChangedSymbol],
    impacted: list[ImpactedSymbol],
) -> str:
    """Ask the LLM for a narrative risk summary."""
    system_prompt = (
        "You are a senior code reviewer. Summarise the PR risk based on the "
        "provided analysis. Focus on behavioral risks, not style. Be concise. "
        "Mention the most important findings and impacted areas."
    )

    findings_text = "\n".join(
        f"- [{f.severity.value}] {f.title}: {f.description}" for f in findings[:10]
    )
    changed_text = "\n".join(
        f"- {cs.fq_name} ({cs.change_type}, {cs.lines_changed} lines)" for cs in changed[:10]
    )
    impacted_text = "\n".join(f"- {imp.fq_name} (distance {imp.distance})" for imp in impacted[:10])

    user_message = (
        f"Diff summary: {diff_summary}\n\n"
        f"Changed symbols:\n{changed_text}\n\n"
        f"Findings:\n{findings_text}\n\n"
        f"Impacted symbols (blast radius):\n{impacted_text}"
    )

    try:
        return await llm.chat(system_prompt, user_message)
    except Exception as e:
        logger.warning("LLM summary generation failed: %s", e)
        return ""
