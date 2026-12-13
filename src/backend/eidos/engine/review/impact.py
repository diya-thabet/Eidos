"""How far a change reaches, and how risky it looks."""

from __future__ import annotations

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


def compute_risk_score(
    changed_symbols: list[ChangedSymbol],
    impacted: list[ImpactedSymbol],
    findings_count: int,
    high_severity_count: int,
) -> tuple[int, str]:
    """
    Compute a 0-100 risk score and risk level.

    Factors:
    - Number of changed symbols
    - Number of impacted symbols (blast radius)
    - Number of findings
    - Severity of findings
    """
    score = 0

    # Changed symbols factor (0-20)
    score += min(len(changed_symbols) * 4, 20)

    # Blast radius factor (0-30)
    score += min(len(impacted) * 3, 30)

    # Findings factor (0-30)
    score += min(findings_count * 5, 30)

    # High severity factor (0-20)
    score += min(high_severity_count * 10, 20)

    score = min(score, 100)

    if score >= 70:
        level = "critical"
    elif score >= 50:
        level = "high"
    elif score >= 25:
        level = "medium"
    else:
        level = "low"

    return score, level
