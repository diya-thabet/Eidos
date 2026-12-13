"""`eidos review`: what the change in a git repository, or in a patch, puts at risk."""

from __future__ import annotations

import argparse
import json
import subprocess
from dataclasses import asdict
from pathlib import Path

from eidos.engine.analyze import analyze_snapshot_files, analyze_sources
from eidos.engine.files import MAX_FILE_SIZE, detect_language, scan_files
from eidos.engine.languages.parser_registry import supported_languages
from eidos.engine.review.diff_parser import parse_unified_diff
from eidos.engine.review.index import CodeIndex, index_of
from eidos.engine.review.models import ReviewReport
from eidos.engine.review.review import review

_LEVELS = ("low", "medium", "high", "critical")
_SHOWN = 10


class GitFailed(RuntimeError):
    """The change could not be read from git."""


def _git(folder: Path, *arguments: str) -> str:
    try:
        result = subprocess.run(
            ["git", "-C", str(folder), "-c", "core.quotepath=off", *arguments],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
        )
    except OSError as error:
        raise GitFailed("git is not installed") from error
    if result.returncode:
        reason = result.stderr.strip().splitlines()
        raise GitFailed(f"git {arguments[0]} failed: {reason[0] if reason else 'unknown error'}")
    return result.stdout


def _starting_point(folder: Path, base: str | None) -> str:
    """Where the branch left `base`, or the last commit."""
    return _git(folder, "merge-base", base, "HEAD").strip() if base else "HEAD"


def changes_in(folder: Path, since: str) -> str:
    """The diff of `folder` since `since`, new files that git does not know yet included."""
    # the prefixes are spelled out because a user's git settings can change them
    tracked = _git(
        folder,
        "diff",
        "--relative",
        "--no-color",
        "--no-ext-diff",
        "--src-prefix=a/",
        "--dst-prefix=b/",
        since,
    )
    return tracked + "".join(_as_added(folder, path) for path in _untracked(folder))


def _as_it_was(folder: Path, since: str, diff: str) -> CodeIndex:
    """The changed files as they were, so that what was removed from them can be followed."""
    sources: dict[str, bytes] = {}
    for file_diff in parse_unified_diff(diff):
        path = file_diff.old_path or file_diff.path
        show = ["git", "-C", str(folder), "show", f"{since}:./{path}"]
        result = subprocess.run(show, capture_output=True)
        if result.returncode == 0:  # a new file has no earlier version
            sources[path] = result.stdout
    return index_of(analyze_sources(sources))


def _untracked(folder: Path) -> list[str]:
    """Files of an analysed kind that git does not know yet; `git diff` leaves them out."""
    listed = _git(folder, "ls-files", "-z", "--others", "--exclude-standard")
    parsed = supported_languages()
    return [p for p in listed.split("\0") if p and detect_language(p) in parsed]


def _as_added(folder: Path, path: str) -> str:
    full = folder / path
    if full.stat().st_size > MAX_FILE_SIZE:
        return ""
    lines = full.read_text(encoding="utf-8", errors="replace").splitlines()
    body = "".join(f"+{line}\n" for line in lines)
    return (
        f"diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n"
        f"@@ -0,0 +1,{len(lines)} @@\n{body}"
    )


def _as_text(report: ReviewReport) -> str:
    lines = [report.diff_summary, f"risk: {report.risk_level} ({report.risk_score}/100)"]
    for f in report.findings:
        # a removed line has no number in the new version of the file
        where = "old line " if f.category.value.startswith("removed_") else "line "
        lines.append(f"  {f.severity.value:<8} {f.file_path}, {where}{f.line}: {f.title}")
    if report.impacted_symbols:
        lines.append("may also be affected:")
        lines += [
            f"  {s.fq_name}  {s.file_path}:{s.start_line}  ({s.distance} call(s) away)"
            for s in report.impacted_symbols[:_SHOWN]
        ]
        hidden = len(report.impacted_symbols) - _SHOWN
        if hidden > 0:
            lines.append(f"  ... and {hidden} more (use --json for all)")
    return "\n".join(lines)


def _run(arguments: argparse.Namespace) -> int:
    folder = arguments.folder.resolve()
    before = None
    if arguments.diff:
        # a patch names no earlier version to read
        diff = arguments.diff.read_text(encoding="utf-8", errors="replace")
    else:
        since = _starting_point(folder, arguments.base)
        diff = changes_in(folder, since)
        before = _as_it_was(folder, since, diff)
    index = index_of(analyze_snapshot_files(folder, scan_files(folder)))
    report = review(diff, index, before=before, new_code=True)
    print(json.dumps(asdict(report), indent=2) if arguments.json else _as_text(report))
    failing = (
        arguments.fail_on is not None
        and report.files_changed
        and _LEVELS.index(report.risk_level) >= _LEVELS.index(arguments.fail_on)
    )
    return 1 if failing else 0


def add_review_command(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = commands.add_parser("review", help="what a change puts at risk")
    parser.add_argument("folder", type=Path, nargs="?", default=Path("."))
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--base", help="compare with where the branch left this one, e.g. main")
    source.add_argument(
        "--diff",
        type=Path,
        help="review this patch file instead (removed symbols are not followed)",
    )
    parser.add_argument("--fail-on", choices=_LEVELS, help="fail from this risk level up")
    parser.add_argument("--json", action="store_true", help="print the full report as JSON")
    parser.set_defaults(run=_run)
