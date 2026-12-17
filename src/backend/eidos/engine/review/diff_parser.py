"""
Unified diff parser.

Parses standard unified diff format (as produced by ``git diff``)
into structured ``FileDiff`` / ``DiffHunk`` objects, and maps
changed lines back to code symbols.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from eidos.engine.review.models import DiffHunk, DiffLine, FileDiff

logger = logging.getLogger(__name__)

# Regex patterns for unified diff
_DIFF_HEADER = re.compile(r"^diff --git a/(.+) b/(.+)$")
_HUNK_HEADER = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
_NEW_FILE = re.compile(r"^new file mode")
_DELETED_FILE = re.compile(r"^deleted file mode")
_RENAME_FROM = re.compile(r"^rename from (.+)")
_RENAME_TO = re.compile(r"^rename to (.+)")
_SIMILARITY = re.compile(r"^similarity index")
# the two file lines of a plain diff, told apart from changed lines by the hunk that follows
_PLAIN_HEADER = re.compile(r"^--- ([^\t\n]+)[^\n]*\n\+\+\+ ([^\t\n]+)[^\n]*\n(?=@@ )", re.MULTILINE)


def parse_unified_diff(diff_text: str) -> list[FileDiff]:
    """
    Parse a unified diff string into a list of ``FileDiff`` objects.

    Handles standard modifications, new/deleted/renamed files,
    multiple hunks per file, and binary files (skipped).
    """
    reader = _Reader()
    for raw_line in _as_git(diff_text).splitlines():
        reader.read(raw_line)
    reader.close_file()

    logger.info("Parsed diff: %d files", len(reader.files))
    return reader.files


class _Reader:
    """Takes a Git diff line by line and collects its files."""

    def __init__(self) -> None:
        self.files: list[FileDiff] = []
        self._file: FileDiff | None = None
        self._hunk: DiffHunk | None = None
        self._old_line = 0
        self._new_line = 0

    def read(self, raw_line: str) -> None:
        header = _DIFF_HEADER.match(raw_line)
        if header:
            self.close_file()
            self._file = FileDiff(path=header.group(2), old_path=header.group(1))
        elif self._file is not None:
            self._read_within(self._file, raw_line)

    def _read_within(self, file: FileDiff, raw_line: str) -> None:
        # metadata, then the index, --- and +++ lines, say nothing about the changed lines
        if _handle_metadata(raw_line, file) or _is_skip_line(raw_line):
            return
        hunk_header = _HUNK_HEADER.match(raw_line)
        if hunk_header:
            self._close_hunk()
            self._hunk, self._old_line, self._new_line = _parse_hunk_header(hunk_header)
        elif self._hunk is not None:
            self._old_line, self._new_line = _parse_content_line(
                raw_line, self._hunk, self._old_line, self._new_line
            )

    def _close_hunk(self) -> None:
        if self._file is not None and self._hunk is not None:
            self._file.hunks.append(self._hunk)
        self._hunk = None

    def close_file(self) -> None:
        self._close_hunk()
        if self._file is not None:
            self.files.append(self._file)
        self._file = None


def _as_git(diff_text: str) -> str:
    """Give a plain unified diff the header lines Git writes, so both are read the same way."""
    if any(_DIFF_HEADER.match(line) for line in diff_text.splitlines()):
        return diff_text
    text = "\n".join(diff_text.splitlines()) + "\n"
    return _PLAIN_HEADER.sub(_git_header, text)


def _git_header(match: re.Match[str]) -> str:
    old, new = match.group(1).strip(), match.group(2).strip()
    path = old.removeprefix("a/") if new == "/dev/null" else new.removeprefix("b/")
    before = path if old == "/dev/null" else old.removeprefix("a/")
    state = "new file mode\n" if old == "/dev/null" else ""
    state = "deleted file mode\n" if new == "/dev/null" else state
    return f"diff --git a/{before} b/{path}\n{state}"


def _handle_metadata(raw_line: str, current_file: FileDiff) -> bool:
    """Handle metadata lines (new/deleted/renamed). Returns True if handled."""
    if _NEW_FILE.match(raw_line):
        current_file.is_new = True
        return True
    if _DELETED_FILE.match(raw_line):
        current_file.is_deleted = True
        return True
    if _RENAME_FROM.match(raw_line):
        current_file.is_renamed = True
        m = _RENAME_FROM.match(raw_line)
        if m:
            current_file.old_path = m.group(1)
        return True
    if _RENAME_TO.match(raw_line):
        current_file.is_renamed = True
        m = _RENAME_TO.match(raw_line)
        if m:
            current_file.path = m.group(1)
        return True
    if _SIMILARITY.match(raw_line):
        return True
    return False


def _is_skip_line(raw_line: str) -> bool:
    """Check if line should be skipped (index, ---, +++)."""
    return raw_line.startswith("index ") or raw_line.startswith("---") or raw_line.startswith("+++")


def _parse_hunk_header(match: re.Match) -> tuple[DiffHunk, int, int]:  # type: ignore[type-arg]
    """Parse @@ hunk header and return (hunk, old_line, new_line)."""
    old_start = int(match.group(1))
    old_count = int(match.group(2) or "1")
    new_start = int(match.group(3))
    new_count = int(match.group(4) or "1")
    hunk = DiffHunk(
        old_start=old_start,
        old_count=old_count,
        new_start=new_start,
        new_count=new_count,
    )
    return hunk, old_start, new_start


def _parse_content_line(
    raw_line: str,
    hunk: DiffHunk,
    old_line: int,
    new_line: int,
) -> tuple[int, int]:
    """Parse a +/-/space content line and return updated line numbers."""
    if raw_line.startswith("+"):
        hunk.lines.append(
            DiffLine(
                number=new_line,
                old_number=0,
                content=raw_line[1:],
                is_added=True,
            )
        )
        new_line += 1
    elif raw_line.startswith("-"):
        hunk.lines.append(
            DiffLine(
                number=0,
                old_number=old_line,
                content=raw_line[1:],
                is_removed=True,
                after=max(new_line - 1, 1),
            )
        )
        old_line += 1
    elif raw_line.startswith(" "):
        hunk.lines.append(
            DiffLine(
                number=new_line,
                old_number=old_line,
                content=raw_line[1:],
            )
        )
        old_line += 1
        new_line += 1
    return old_line, new_line


def map_lines_to_symbols(
    file_diff: FileDiff,
    symbols: list[dict[str, Any]],
    *,
    lines: str = "both",
) -> list[dict[str, Any]]:
    """
    Map changed lines in a file diff to symbols that overlap those lines.

    Args:
        file_diff: The parsed diff for one file.
        symbols: List of symbol dicts with start_line, end_line, fq_name, kind.
        lines: Which version the symbols' line numbers belong to. "old": before the change.
            "added": after it, looking only at added lines. "new": after it, counting a removal
            where it happened. "both": the version is not known.

    Returns:
        List of symbol dicts that overlap with changed lines, augmented
        with ``lines_changed`` count and ``change_type``.
    """
    removed = [ln for ln in file_diff.removed_lines if ln.old_number > 0]
    changed_lines = set() if lines == "old" else file_diff.changed_line_numbers
    removed_line_numbers = set()
    if lines in ("both", "old"):
        removed_line_numbers = {ln.old_number for ln in removed}
    elif lines == "new":
        removed_line_numbers = {ln.after for ln in removed}

    matched: list[dict[str, Any]] = []
    seen: set[str] = set()

    for sym in symbols:
        fq = sym.get("fq_name", "")
        if fq in seen:
            continue

        start = sym.get("start_line", 0)
        end = sym.get("end_line", 0)
        sym_range = set(range(start, end + 1))

        overlap_added = len(changed_lines & sym_range)
        overlap_removed = len(removed_line_numbers & sym_range)
        total_overlap = overlap_added + overlap_removed

        if total_overlap > 0:
            seen.add(fq)

            if file_diff.is_new:
                change_type = "added"
            elif file_diff.is_deleted:
                change_type = "deleted"
            else:
                change_type = "modified"

            matched.append(
                {
                    **sym,
                    "lines_changed": total_overlap,
                    "change_type": change_type,
                }
            )

    return matched
