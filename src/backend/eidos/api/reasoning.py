"""
API endpoints for the Explain / Q&A engine.

Provides structured question-answering over indexed codebases
with evidence, confidence, and verification checklists.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from eidos.api.dependencies import verify_snapshot
from eidos.api.llm_providers import get_llm_config_from_provider
from eidos.auth.scopes import require_scope
from eidos.core.config import settings
from eidos.reasoning.answer_builder import build_answer
from eidos.reasoning.llm_client import LLMConfig, create_llm_client
from eidos.reasoning.models import Answer, QuestionType
from eidos.reasoning.question_router import build_open_question, build_question
from eidos.reasoning.retriever import retrieve_context
from eidos.reasoning.usage_questions import answer_usage
from eidos.storage.database import get_db
from eidos.storage.models import RepoSnapshot

router = APIRouter(dependencies=[Depends(require_scope("read:analysis"))])


# ---------------------------------------------------------------------------
# Request / response schemas
# ---------------------------------------------------------------------------


class AskRequest(BaseModel):
    """User question."""

    question: str
    target_symbol: str | None = None


class EvidenceOut(BaseModel):
    file_path: str
    symbol_fq_name: str = ""
    start_line: int = 0
    end_line: int = 0
    snippet: str = ""
    relevance: str = ""


class VerificationOut(BaseModel):
    description: str
    how_to_verify: str = ""


class AskResponse(BaseModel):
    """Structured answer."""

    question: str
    question_type: str
    answer_text: str
    evidence: list[EvidenceOut]
    confidence: str
    verification: list[VerificationOut]
    related_symbols: list[str]
    rag_context: dict[str, Any] = Field(default_factory=dict)
    error: str = ""


class ClassifyResponse(BaseModel):
    """Question classification result."""

    question: str
    question_type: str
    target_symbol: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.post(
    "/{repo_id}/snapshots/{snapshot_id}/ask",
    response_model=AskResponse,
    summary="Ask a question about the codebase",
)
async def ask_question(
    repo_id: str,
    snapshot_id: str,
    body: AskRequest,
    db: AsyncSession = Depends(get_db),
    _snap: RepoSnapshot = Depends(verify_snapshot),
    provider_id: str | None = Query(None, description="LLM provider ID to use"),
    model: str | None = Query(None, description="Model override"),
) -> Any:
    """
    Ask a natural-language question about a snapshot of the codebase.

    The system:
    1. Classifies the question (architecture, flow, component, impact, usage).
       "Who calls X?" is answered from the graph at once, without steps 2 and 3
    2. Retrieves relevant context (vector search + graph expansion)
    3. Generates a structured answer with evidence and verification

    Works with or without an LLM. Without LLM, returns deterministic
    answers based on code graph analysis.

    Supports dynamic provider/model selection via query params.
    """

    # Build structured question
    question = build_question(body.question, snapshot_id)
    if body.target_symbol:
        question.target_symbol = body.target_symbol

    if question.question_type == QuestionType.USAGE:
        found = await answer_usage(db, question)
        if found:
            return _response(found)
        question = build_open_question(body.question, snapshot_id)

    # Retrieve context
    context = await retrieve_context(db, question)

    # Create LLM client (or stub) - try DB provider first, then env fallback
    llm_config = await get_llm_config_from_provider(
        db, provider_id=provider_id, model_override=model
    )
    if llm_config is None:
        llm_config = _get_llm_config()
    llm = create_llm_client(llm_config)

    # Build answer
    answer = await build_answer(question, context, llm)

    return _response(answer)


@router.post(
    "/{repo_id}/snapshots/{snapshot_id}/classify",
    response_model=ClassifyResponse,
    summary="Classify a question (debug endpoint)",
)
async def classify_question_endpoint(
    repo_id: str,
    snapshot_id: str,
    body: AskRequest,
    db: AsyncSession = Depends(get_db),
    _snap: RepoSnapshot = Depends(verify_snapshot),
) -> Any:
    """Debug endpoint: see how a question is classified without generating an answer."""
    question = build_question(body.question, snapshot_id)
    if body.target_symbol:
        question.target_symbol = body.target_symbol
    return ClassifyResponse(
        question=question.text,
        question_type=question.question_type.value,
        target_symbol=question.target_symbol,
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _response(answer: Answer) -> AskResponse:
    return AskResponse(
        question=answer.question,
        question_type=answer.question_type,
        answer_text=answer.answer_text,
        evidence=[
            EvidenceOut(
                file_path=e.file_path,
                symbol_fq_name=e.symbol_fq_name,
                start_line=e.start_line,
                end_line=e.end_line,
                snippet=e.snippet,
                relevance=e.relevance,
            )
            for e in answer.evidence
        ],
        confidence=answer.confidence.value,
        verification=[
            VerificationOut(description=v.description, how_to_verify=v.how_to_verify)
            for v in answer.verification
        ],
        related_symbols=answer.related_symbols,
        rag_context=answer.rag_context,
        error=answer.error,
    )


def _get_llm_config() -> LLMConfig | None:
    """Build LLM config from env settings (fallback)."""
    if settings.llm_base_url:
        return LLMConfig(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            model=settings.llm_model,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
            timeout=settings.llm_timeout,
        )
    return None
