"""Scoring for `tools/eval/search_by_meaning.py`; questions and pass mark were fixed first."""

from __future__ import annotations

from dataclasses import dataclass

TOP = 5


def matches(fq_name: str, expect: list[str]) -> bool:
    return any(part in expect for part in fq_name.split(".")[-2:])


def rank_of(fq_names: list[str], expect: list[str]) -> int:
    """1 to 5: where the first expected symbol stands; 0: not among the first five."""
    return next((i for i, name in enumerate(fq_names[:TOP], 1) if matches(name, expect)), 0)


@dataclass
class Summary:
    hits: int
    total: int
    mrr: float
    by_kind: dict[str, str]


def summarise(ranks: list[tuple[str, int]]) -> Summary:
    kinds: dict[str, list[int]] = {}
    for kind, rank in ranks:
        found, asked = kinds.get(kind, [0, 0])
        kinds[kind] = [found + bool(rank), asked + 1]
    return Summary(
        hits=sum(1 for _, rank in ranks if rank),
        total=len(ranks),
        mrr=sum(1 / rank for _, rank in ranks if rank) / len(ranks),
        by_kind={kind: f"{found}/{asked}" for kind, (found, asked) in kinds.items()},
    )
