"""Code that only moved: nothing was removed, and nothing is new."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace

from eidos.engine.review.models import DiffLine, FileDiff

# lines in a row that must be equal: one alone, like `return None`, is a coincidence
_BLOCK = 3

Block = tuple[str, ...]


def _blocks(lines: list[DiffLine]) -> Iterator[tuple[Block, list[DiffLine]]]:
    """Every few lines in a row, without their indentation and without blank lines."""
    written = [line for line in lines if line.content.strip()]
    for start in range(len(written) - _BLOCK + 1):
        part = written[start : start + _BLOCK]
        yield tuple(line.content.strip() for line in part), part


def moved_lines(files: list[FileDiff]) -> set[int]:
    """The ids of the lines that were removed in one place and added in another."""
    removed = [block for file in files for block in _blocks(file.removed_lines)]
    added = [block for file in files for block in _blocks(file.added_lines)]
    both = {text for text, _ in removed} & {text for text, _ in added}
    return {id(line) for text, part in removed + added if text in both for line in part}


def without(moved: set[int], file: FileDiff) -> FileDiff:
    hunks = [
        replace(hunk, lines=[line for line in hunk.lines if id(line) not in moved])
        for hunk in file.hunks
    ]
    return replace(file, hunks=hunks)
