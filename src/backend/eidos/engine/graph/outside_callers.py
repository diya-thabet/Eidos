"""Code that something outside the repository calls: a test runner or a framework.

Nothing in the code calls it, so without this it looks dead.
"""

from __future__ import annotations

import re

from eidos.engine.graph.models import SymbolInfo

_TEST_FOLDERS = frozenset({"test", "tests", "__tests__", "e2e"})
# `Shop.Tests`, `CartTest`: the capital keeps `Latest` out
_CAMEL_TEST = re.compile(r"[A-Za-z0-9._]Tests?$")
_TEST_FILE = re.compile(r"^test_|_test$|\.(test|spec)$|^conftest$")

# decorators that change a function and leave it to be called by name
_WRAPPING_MODULES = frozenset(
    {"abc", "contextlib", "dataclasses", "functools", "typing", "typing_extensions"}
)
_ACCESSORS = frozenset({"setter", "getter", "deleter"})
# decorators that register a function though they are imported by name
_REGISTERING = frozenset(
    {"field_validator", "model_validator", "receiver", "shared_task", "validator"}
)


def is_test_file(path: str) -> bool:
    """Judged by the naming conventions of the languages we read, not by the letters `test`."""
    *folders, file = path.replace("\\", "/").split("/")
    stem = file.rsplit(".", 1)[0]
    if _TEST_FILE.search(stem) or _CAMEL_TEST.search(stem):
        return True
    return any(f.lower() in _TEST_FOLDERS or _CAMEL_TEST.search(f) for f in folders)


def is_registered(symbol: SymbolInfo) -> bool:
    """Handed to a framework by a decorator: `@router.get`, `@app.task`, `@event.listens_for`."""
    return any(_registers(decorator) for decorator in symbol.modifiers)


def _registers(decorator: str) -> bool:
    owner, _, last = decorator.rpartition(".")
    if not owner:
        return last in _REGISTERING
    return owner.split(".")[0] not in _WRAPPING_MODULES and last not in _ACCESSORS


def is_called_from_outside(symbol: SymbolInfo) -> bool:
    return is_test_file(symbol.file_path) or is_registered(symbol)
