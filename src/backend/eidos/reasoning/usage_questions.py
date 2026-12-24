""" "Who calls X?" and "what does X call?": answered from the graph, without a model."""

from __future__ import annotations

import re
from dataclasses import dataclass

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from eidos.reasoning.models import Answer, Confidence, Evidence, Question, QuestionType
from eidos.storage.models import Edge, Symbol

MAX_PLACES = 30
MAX_SAME_NAME = 5

_VERBS = {
    "calls": "calls",
    "uses": "uses",
    "inherits": "inherits from",
    "implements": "implements",
}
_KIND = r"(?:the\s+)?(?:(?:function|method|class|component|interface)\s+)?"
_NAME = _KIND + r"`?(?P<name>[A-Za-z_][\w.]*\w|[A-Za-z_])(?:\(\))?`?"
# only a question that ends there: "and why is it slow?" needs more than a list
_END = r"(?:\s+from)?(?:\s+(?:anywhere|directly|in\s+(?:the|this)\s+\w+))?\s*[?.!]*\s*$"
_THINGS = r"(?:\s+(?:functions?|methods?|classes|code|components?))?"
_WHO = re.compile(
    rf"(?:\b(?:who|what|which){_THINGS}\s+(?:is\s+|are\s+)?"
    r"(?:calls?|uses?|invokes?|calling|using|invoking)\s+"
    rf"|\b(?:callers|users|usages|uses)\s+of\s+){_NAME}{_END}",
    re.IGNORECASE,
)
_WHERE = re.compile(
    rf"^\s*(?:where\s+)?is\s+{_NAME}\s+(?:called|used|invoked){_END}", re.IGNORECASE
)
_WHAT = re.compile(
    rf"\b(?:what|which){_THINGS}\s+does\s+{_NAME}\s+(?:call|use|invoke){_END}", re.IGNORECASE
)


@dataclass(frozen=True)
class Usage:
    name: str
    # who uses it, or what it uses
    incoming: bool


def asked_usage(text: str) -> Usage | None:
    for pattern, incoming in ((_WHAT, False), (_WHO, True), (_WHERE, True)):
        found = pattern.search(text)
        if found:
            return Usage(found["name"], incoming)
    return None


def _looks_like_code(name: str) -> bool:
    return "_" in name or "." in name or name != name.lower()


async def answer_usage(db: AsyncSession, question: Question) -> Answer | None:
    """The places, or None when the name is an ordinary word and no symbol."""
    asked = asked_usage(question.text)
    if asked is None:
        return None
    name = question.target_symbol or asked.name
    symbols = await _named(db, question.snapshot_id, name)
    if not symbols:
        return _unknown(question, name) if _looks_like_code(name) else None

    answer = _answer(question, "", Confidence.HIGH)
    parts = []
    for symbol in symbols:
        edges = await _edges(db, question.snapshot_id, symbol, asked.incoming)
        parts.append(_as_text(symbol, edges, asked.incoming))
        answer.evidence += [_evidence(edge, symbol) for edge in edges[:MAX_PLACES]]
        if not edges:
            answer.confidence = Confidence.MEDIUM

    unresolved = 0
    if asked.incoming:
        unresolved = await _unresolved(db, question.snapshot_id, symbols[0].name)
    if unresolved:
        answer.confidence = Confidence.MEDIUM
        parts.append(
            f"{_count(unresolved, 'more call')} to something named `{symbols[0].name}` "
            "could not be tied to one definition."
        )
    answer.answer_text = "\n\n".join(parts)
    answer.related_symbols = list(dict.fromkeys(e.symbol_fq_name for e in answer.evidence))
    return answer


def _answer(question: Question, text: str, confidence: Confidence) -> Answer:
    return Answer(
        question=question.text,
        question_type=QuestionType.USAGE.value,
        answer_text=text,
        confidence=confidence,
    )


def _unknown(question: Question, name: str) -> Answer:
    text = (
        f"Nothing named `{name}` was found in this snapshot. Check the spelling, or search for it."
    )
    return _answer(question, text, Confidence.LOW)


async def _named(db: AsyncSession, snapshot_id: str, name: str) -> list[Symbol]:
    """The symbol of that full name, else all whose name ends in it. Overloads count once."""
    rows = await db.scalars(
        select(Symbol)
        .where(
            Symbol.snapshot_id == snapshot_id,
            or_(Symbol.fq_name == name, Symbol.fq_name.endswith(f".{name}", autoescape=True)),
        )
        .order_by(Symbol.fq_name, Symbol.start_line)
    )
    found: dict[str, Symbol] = {}
    for row in rows:
        found.setdefault(row.fq_name, row)
    if name in found:
        return [found[name]]
    return list(found.values())[:MAX_SAME_NAME]


async def _edges(db: AsyncSession, snapshot_id: str, symbol: Symbol, incoming: bool) -> list[Edge]:
    """Uses of the symbol or its members by others, or by it of others."""
    members = await db.scalars(
        select(Symbol.fq_name).where(
            Symbol.snapshot_id == snapshot_id, Symbol.parent_fq_name == symbol.fq_name
        )
    )
    own = {symbol.fq_name, *members}
    here, there = Edge.target_fq_name, Edge.source_fq_name
    if not incoming:
        here, there = there, here
    rows = await db.scalars(
        select(Edge)
        .where(
            Edge.snapshot_id == snapshot_id,
            Edge.edge_type.in_(_VERBS),
            here.in_(own),
            or_(there.not_in(own), there == symbol.fq_name),
        )
        .order_by(Edge.file_path, Edge.line, Edge.id)
    )
    return list(rows)


async def _unresolved(db: AsyncSession, snapshot_id: str, name: str) -> int:
    """Calls whose definition the analysis could not tell keep the bare name."""
    defined = select(Symbol.id).where(Symbol.snapshot_id == snapshot_id, Symbol.fq_name == name)
    count = await db.scalar(
        select(func.count())
        .select_from(Edge)
        .where(
            Edge.snapshot_id == snapshot_id,
            Edge.edge_type == "calls",
            Edge.target_fq_name == name,
            ~defined.exists(),
        )
    )
    return count or 0


def _count(number: int, thing: str) -> str:
    return f"{number} {thing}{'' if number == 1 else 's'}"


def _as_text(symbol: Symbol, edges: list[Edge], incoming: bool) -> str:
    name = f"`{symbol.fq_name}`"
    if not edges and incoming:
        return (
            f"No use of {name} was found in this code. A framework, a test runner or another "
            "repository may still use it."
        )
    if not edges:
        return f"{name} uses nothing that was found in this code."
    title = (
        f"is used in {_count(len(edges), 'place')}:"
        if incoming
        else (f"uses {_count(len(edges), 'thing')}:")
    )
    lines = [_line(edge, symbol.fq_name, incoming) for edge in edges[:MAX_PLACES]]
    if len(edges) > MAX_PLACES:
        lines.append(f"- and {len(edges) - MAX_PLACES} more")
    return "\n".join([f"{name} {title}", "", *lines])


def _line(edge: Edge, asked: str, incoming: bool) -> str:
    subject = "it" if edge.source_fq_name == asked else f"`{edge.source_fq_name}`"
    object_ = "it" if incoming and edge.target_fq_name == asked else f"`{edge.target_fq_name}`"
    return f"- {subject} {_VERBS[edge.edge_type]} {object_} (`{edge.file_path}:{edge.line}`)"


def _evidence(edge: Edge, symbol: Symbol) -> Evidence:
    outgoing = edge.source_fq_name == symbol.fq_name
    return Evidence(
        file_path=edge.file_path or "",
        symbol_fq_name=edge.target_fq_name if outgoing else edge.source_fq_name,
        start_line=edge.line or 0,
        end_line=edge.line or 0,
        relevance=f"{edge.source_fq_name} {_VERBS[edge.edge_type]} {edge.target_fq_name}",
    )
