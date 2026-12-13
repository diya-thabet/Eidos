"""Find the statements about code in a Markdown document.

Only text in backticks is read, and only when its shape says what it is. Everything else is left
alone: a checker that reports every word it cannot judge is not read.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass

from eidos.engine.files import LANGUAGE_MAP

# a missing file of one of these kinds is a broken statement; "package.json" may name a kind of file
SOURCE_EXTENSIONS = frozenset(
    ".py .pyi .ts .tsx .js .jsx .java .cs .go .rs .c .h .cpp .cc .hpp .kt .rb .php .swift".split()
)
_PATH_EXTENSIONS = SOURCE_EXTENSIONS | frozenset(LANGUAGE_MAP) | {".md", ".toml", ".sh", ".ps1"}

_SPAN = re.compile(r"(?<!`)`([^`\n]+)`(?!`)")
_FENCE = re.compile(r"^\s*(```|~~~)")
_SYMBOL = re.compile(r"^[A-Za-z_]\w*(?:(?:\.|::)[A-Za-z_]\w*)*(\(\))?$")
# "2026-MM-DD" and "issue-NNN" describe how to name a file; they name none
_PLACEHOLDER = re.compile(r"YYYY|NNN|XXX|MM-DD|\.\.\.")
_CALL = re.compile(r"`([^`\n]+\(\))`\s+calls\s+`([^`\n]+\(\))`")
_IGNORE = "eidos: ignore"
# `` `like this` `` shows markup: it states nothing
_QUOTED = re.compile(r"``.+?``")


@dataclass(frozen=True)
class Claim:
    kind: str  # "path", "symbol" or "call"
    text: str
    line: int
    callee: str = ""


def _is_path(span: str) -> bool:
    if _PLACEHOLDER.search(span):
        return False
    if span.startswith(("/", "-")) or "://" in span or any(c in span for c in " <>{}*$~|?=&"):
        return False
    name = span.rstrip("/").rsplit("/", 1)[-1]
    extension = "." + name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if name.startswith(".") and name.count(".") == 1:
        return False  # ".py" names a kind of file, ".env" a file that is rarely committed
    if "/" in span:
        return span.endswith("/") or extension in _PATH_EXTENSIONS
    return extension in SOURCE_EXTENSIONS


def _is_symbol(span: str) -> bool:
    match = _SYMBOL.match(span)
    if match is None:
        return False
    return match.group(1) is not None or "." in span or "::" in span


def _claims_on(line: str, number: int) -> Iterator[Claim]:
    line = _QUOTED.sub("", line)
    for caller, callee in _CALL.findall(line):
        yield Claim("call", caller, number, callee)
    for span in _SPAN.findall(line):
        span = re.sub(r":\d+$", "", span.strip())
        if _is_path(span):
            yield Claim("path", span, number)
        elif _is_symbol(span) and "." + span.rsplit(".", 1)[-1] not in _PATH_EXTENSIONS:
            yield Claim("symbol", span, number)


def find_claims(document: str) -> Iterator[Claim]:
    """Every checkable statement, with the line it is on. Fenced examples are skipped."""
    fence = ""
    for number, line in enumerate(document.splitlines(), start=1):
        marker = _FENCE.match(line)
        if marker:
            fence = "" if fence == marker.group(1) else fence or marker.group(1)
        elif not fence and _IGNORE not in line:
            yield from _claims_on(line, number)
