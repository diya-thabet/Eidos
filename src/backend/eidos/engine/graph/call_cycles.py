"""
Function-level cycle detection using Tarjan's SCC algorithm.

Detects:
- Direct recursion (size-1 SCC)
- Mutual recursion / circular call chains (size-2+ SCC)
"""

from __future__ import annotations

from dataclasses import dataclass, field

from eidos.engine.graph.cycles import knots, shortest_cycle


@dataclass
class CallCycle:
    """A single call cycle (strongly connected component)."""

    members: list[str]
    size: int
    cycle_path: list[str]
    files: list[str]


@dataclass
class CallCycleReport:
    """Full cycle detection report for a snapshot."""

    total_cycles: int = 0
    direct_recursion_count: int = 0
    mutual_recursion_count: int = 0
    largest_cycle_size: int = 0
    cycles: list[CallCycle] = field(default_factory=list)
    direct_recursions: list[str] = field(default_factory=list)


def detect_call_cycles(
    callees: dict[str, list[str]],
    symbol_files: dict[str, str] | None = None,
) -> CallCycleReport:
    """Find call cycles using Tarjan's strongly connected components algorithm.

    Args:
        callees: Adjacency list mapping fq_name -> list of called fq_names.
        symbol_files: Optional mapping of fq_name -> file_path for context.

    Returns:
        CallCycleReport with all detected cycles.
    """
    symbol_files = symbol_files or {}

    # Detect direct recursion (self-loops) before SCC
    direct_recursions: list[str] = []
    for src, targets in callees.items():
        if src in targets:
            direct_recursions.append(src)

    report = CallCycleReport()
    report.direct_recursion_count = len(direct_recursions)
    report.direct_recursions = sorted(direct_recursions)

    for scc in knots(callees):
        report.mutual_recursion_count += 1
        files = sorted({symbol_files.get(m, "") for m in scc if m in symbol_files})
        cycle_path = shortest_cycle(scc[0], callees, set(scc))

        report.cycles.append(
            CallCycle(
                members=scc,
                size=len(scc),
                cycle_path=cycle_path,
                files=[f for f in files if f],
            )
        )

    report.total_cycles = report.mutual_recursion_count
    if report.cycles:
        report.largest_cycle_size = max(c.size for c in report.cycles)

    # Sort cycles by size descending
    report.cycles.sort(key=lambda c: c.size, reverse=True)

    return report
