"""What is embedded for a symbol: the text that reached the pass mark in the 2026-12-17 measurement.

Do not change it to raise a score; measure on questions that were not used to tune it.
"""

from __future__ import annotations

import re

SOURCE_LINES = 20
MAX_LENGTH = 1500
_TEST_PARTS = ("tests", "test", "e2e")


def words(name: str) -> str:
    """`JobQueue` and `job_queue` both become words a model knows."""
    return re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", name).replace("_", " ").strip()


def is_test(fq_name: str) -> bool:
    """Test code is not what people ask about, and would crowd out what they do."""
    return any(part in _TEST_PARTS or part.startswith("test_") for part in fq_name.split("."))


def symbol_document(name: str, fq_name: str, source: str) -> str:
    """The words of the name, the words of where it lives, and the start of its source."""
    body = "\n".join(source.splitlines()[:SOURCE_LINES])
    return f"{words(name)}\n{words(fq_name.replace('.', ' '))}\n{body}"[:MAX_LENGTH]
