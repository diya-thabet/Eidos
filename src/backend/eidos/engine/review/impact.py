"""How far a change reaches, and how risky it looks."""

from __future__ import annotations

import math

from eidos.engine.graph.outside_callers import is_test_file
from eidos.engine.review.index import CodeIndex
from eidos.engine.review.models import ChangedSymbol, ImpactedSymbol

MAX_HOPS = 3
MAX_IMPACTED = 50


def find_impacted(
    index: CodeIndex, changed: list[ChangedSymbol], max_hops: int = MAX_HOPS
) -> list[ImpactedSymbol]:
    """Who calls what changed, then who calls them: what else might break."""
    visited = {symbol.fq_name for symbol in changed}
    frontier = sorted(visited)
    impacted: list[ImpactedSymbol] = []

    for distance in range(1, max_hops + 1):
        reached: list[str] = []
        for fq_name in frontier:
            for caller in index.callers_of(fq_name):
                if caller in visited or len(impacted) >= MAX_IMPACTED:
                    continue
                visited.add(caller)
                reached.append(caller)
                symbol = index.symbols.get(caller)
                if symbol:
                    impacted.append(
                        ImpactedSymbol(
                            fq_name=caller,
                            kind=symbol["kind"],
                            file_path=symbol["file_path"],
                            start_line=symbol["start_line"],
                            end_line=symbol["end_line"],
                            distance=distance,
                        )
                    )
        frontier = sorted(reached)

    return sorted(impacted, key=lambda symbol: (symbol.distance, symbol.fq_name))


_LEVELS = ((70, "critical"), (50, "high"), (25, "medium"), (0, "low"))


def _part(most: int, count: int, usual: int) -> float:
    """Rises with `count` towards `most`; at `usual`, about two thirds of the way."""
    return most * (1 - math.exp(-count / usual))


def compute_risk_score(
    changed_symbols: list[ChangedSymbol],
    impacted: list[ImpactedSymbol],
    findings_count: int,
    high_severity_count: int,
) -> tuple[int, str]:
    """A 0-100 risk score and its level.

    What matters most is what else depends on the change and what looks dangerous in it. Tests
    and new code break nobody, so they do not count.
    """
    changed = [
        symbol
        for symbol in changed_symbols
        if symbol.change_type != "added" and not is_test_file(symbol.file_path)
    ]
    reached = [symbol for symbol in impacted if not is_test_file(symbol.file_path)]
    score = round(
        _part(15, len(changed), usual=10)
        + _part(35, len(reached), usual=12)
        + _part(20, findings_count, usual=8)
        + _part(30, high_severity_count, usual=3)
    )
    level = next(name for least, name in _LEVELS if score >= least)
    return score, level
