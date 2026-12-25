"""Review a unified diff against what is known about the code."""

from __future__ import annotations

from typing import Any

from eidos.engine.graph.outside_callers import is_test_file
from eidos.engine.review.diff_parser import map_lines_to_symbols, parse_unified_diff
from eidos.engine.review.heuristics import run_all_heuristics
from eidos.engine.review.impact import MAX_HOPS, compute_risk_score, find_impacted
from eidos.engine.review.index import CodeIndex
from eidos.engine.review.models import (
    ChangedSymbol,
    FileDiff,
    FindingCategory,
    ReviewFinding,
    ReviewReport,
    Severity,
)
from eidos.engine.review.moves import moved_lines, without


def review(
    diff_text: str,
    index: CodeIndex,
    *,
    before: CodeIndex | None = None,
    max_hops: int = MAX_HOPS,
    new_code: bool = False,
) -> ReviewReport:
    """What the change in `diff_text` puts at risk.

    `before` is the index of the changed files as they were. With it, removed and renamed symbols
    are followed. `new_code` says that `index` was read from the files as they are now.
    """
    # Step 1: Parse diff
    file_diffs = parse_unified_diff(diff_text)

    if not file_diffs:
        return ReviewReport(
            snapshot_id="",
            diff_summary="Empty diff -- no changes detected.",
            files_changed=[],
        )

    # Step 2: Map changed lines to symbols
    all_changed_symbols: list[ChangedSymbol] = []
    all_findings: list[ReviewFinding] = []

    moved = moved_lines(file_diffs)
    for fd in file_diffs:
        # Look up symbols in this file
        if before is None:
            symbols = index.symbols_in(fd.path)
            matched = map_lines_to_symbols(fd, symbols, lines="new" if new_code else "both")
        else:
            matched = _compare(fd, before, index)

        for m in matched:
            all_changed_symbols.append(
                ChangedSymbol(
                    fq_name=m["fq_name"],
                    kind=m["kind"],
                    file_path=m.get("file_path", fd.path),
                    start_line=m.get("start_line", 0),
                    end_line=m.get("end_line", 0),
                    change_type=m.get("change_type", "modified"),
                    lines_changed=m.get("lines_changed", 0),
                )
            )

        # Step 3: Run heuristics on each file
        all_findings.extend(run_all_heuristics(without(moved, fd)))

    # Deduplicate findings by (category, file, line)
    seen_findings: set[tuple[str, str, int]] = set()
    unique_findings: list[ReviewFinding] = []
    for f in all_findings:
        key = (f.category.value, f.file_path, f.line)
        if key not in seen_findings:
            seen_findings.add(key)
            unique_findings.append(f)
    all_findings = unique_findings

    # Add high-fan-in findings for changed symbols
    for cs in all_changed_symbols:
        fan_in = len(index.callers_of(cs.fq_name))
        if fan_in >= 5 and not is_test_file(cs.file_path):
            all_findings.append(
                ReviewFinding(
                    category=FindingCategory.HIGH_FAN_IN_CHANGE,
                    severity=Severity.HIGH,
                    title=f"Changed symbol with high fan-in ({fan_in} callers)",
                    description=(
                        f"`{cs.fq_name}` has {fan_in} callers -- changes here have wide impact."
                    ),
                    file_path=cs.file_path,
                    line=cs.start_line,
                    symbol_fq_name=cs.fq_name,
                    suggestion="Verify all callers still work correctly with the change.",
                )
            )

    # Step 4: Impact analysis (blast radius)
    impacted = find_impacted(index, all_changed_symbols, max_hops=max_hops)

    # Step 5: Risk score
    high_count = sum(1 for f in all_findings if f.severity in (Severity.CRITICAL, Severity.HIGH))
    risk_score, risk_level = compute_risk_score(
        all_changed_symbols, impacted, len(all_findings), high_count
    )

    # Step 6: Build diff summary
    total_added = sum(len(fd.added_lines) for fd in file_diffs)
    total_removed = sum(len(fd.removed_lines) for fd in file_diffs)
    diff_summary = (
        f"{len(file_diffs)} file(s) changed, "
        f"+{total_added} additions, -{total_removed} deletions, "
        f"{len(all_changed_symbols)} symbol(s) affected."
    )

    return ReviewReport(
        snapshot_id="",
        diff_summary=diff_summary,
        files_changed=[fd.path for fd in file_diffs],
        changed_symbols=all_changed_symbols,
        findings=all_findings,
        impacted_symbols=impacted,
        risk_score=risk_score,
        risk_level=risk_level,
    )


def _compare(fd: FileDiff, before: CodeIndex, after: CodeIndex) -> list[dict[str, Any]]:
    """The symbols of one file that the change added, modified or removed."""
    old_path = fd.old_path or fd.path
    new = {
        s["fq_name"]: {
            **s,
            "change_type": "modified" if s["fq_name"] in before.symbols else "added",
        }
        for s in map_lines_to_symbols(fd, after.symbols_in(fd.path), lines="added")
    }
    for symbol in map_lines_to_symbols(fd, before.symbols_in(old_path), lines="old"):
        fq_name = symbol["fq_name"]
        if fq_name in new:
            continue
        if fq_name in after.symbols:
            lines_changed = symbol["lines_changed"]
            new[fq_name] = {**after.symbols[fq_name], "lines_changed": lines_changed}
            new[fq_name]["change_type"] = "modified"
        else:
            new[fq_name] = {**symbol, "change_type": "deleted"}
            # nothing is called that any more: its callers are the calls left unmatched
            after.callers[fq_name] = after.unresolved.get(symbol["name"], [])
    return list(new.values())
