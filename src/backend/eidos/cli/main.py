"""`eidos analyze <folder>`: what is in the code, and what looks wrong."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from collections import Counter
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from eidos.engine.analyze import ParsingFailed, analyze_snapshot_files
from eidos.engine.files import scan_files
from eidos.engine.rules.code_health import run_health_check

_SEVERITY_ORDER = {"critical": 0, "error": 1, "warning": 2, "info": 3}
_SHOWN = 20


def build_report(folder: Path) -> dict[str, Any]:
    """Analyse `folder` and return the result as plain data."""
    graph = analyze_snapshot_files(folder, scan_files(folder))
    return {
        "files": len(graph.files),
        "symbols": dict(Counter(symbol.kind.value for symbol in graph.symbols.values())),
        "relationships": len(graph.edges),
        "dependencies": len(graph.dependencies),
        "findings": sort_findings(
            {
                "rule": finding.rule_id,
                "name": finding.rule_name,
                "severity": finding.severity,
                "file": finding.file_path,
                "line": finding.line,
                "symbol": finding.symbol_fq_name,
                "message": finding.message,
            }
            for finding in run_health_check(graph).findings
        ),
    }


def sort_findings(findings: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Worst first, and those that point at a line before those about a whole module."""
    return sorted(
        findings,
        key=lambda f: (
            _SEVERITY_ORDER.get(f["severity"], 9),
            not f["file"],
            f["file"],
            f["line"],
            f["rule"],
        ),
    )


def _location(finding: dict[str, Any]) -> str:
    return f"{finding['file']}:{finding['line']}" if finding["file"] else finding["symbol"]


def as_text(report: dict[str, Any]) -> str:
    findings = report["findings"]
    counts = Counter(finding["severity"] for finding in findings)
    summary = ", ".join(
        f"{counts[severity]} {severity}" for severity in _SEVERITY_ORDER if counts[severity]
    )
    lines = [
        f"{report['files']} files, {sum(report['symbols'].values())} symbols, "
        f"{report['relationships']} relationships, {report['dependencies']} dependencies",
        f"{len(findings)} findings" + (f": {summary}" if summary else ""),
    ]
    lines += [
        f"  {f['severity']:<8} {f['rule']:<6} {_location(f)}  {f['message']}"
        for f in findings[:_SHOWN]
    ]
    if len(findings) > _SHOWN:
        lines.append(f"  ... and {len(findings) - _SHOWN} more (use --json for all)")
    return "\n".join(lines)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="eidos", description="Facts about a codebase.")
    commands = parser.add_subparsers(dest="command", required=True)
    analyze = commands.add_parser("analyze", help="analyse a folder and list what looks wrong")
    analyze.add_argument("folder", type=Path)
    analyze.add_argument("--json", action="store_true", help="print the full report as JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.WARNING, stream=sys.stderr)
    # names from source code do not fit every console's default encoding
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = _parser()
    arguments = parser.parse_args(argv)
    if not arguments.folder.is_dir():
        parser.error(f"not a folder: {arguments.folder}")
    try:
        report = build_report(arguments.folder.resolve())
    except ParsingFailed as error:
        print(f"eidos: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2) if arguments.json else as_text(report))
    return 0
