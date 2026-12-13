"""The engine is a library: no database, no web framework, nothing from the server (ADR 0002)."""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
ENGINE = BACKEND / "eidos" / "engine"
SERVER_LIBRARIES = ("sqlalchemy", "alembic", "asyncpg", "fastapi", "starlette", "pydantic_settings")


def _modules() -> list[Path]:
    return sorted(ENGINE.rglob("*.py"))


def _imported_names(path: Path) -> list[str]:
    names: list[str] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            # a relative import stays inside the engine unless it climbs out, which is refused
            names.append("relative" if node.level else node.module or "")
    return names


def _is_forbidden(name: str) -> bool:
    if name == "relative" or name.split(".")[0] in SERVER_LIBRARIES:
        return True
    return name.split(".")[0] == "eidos" and not (name + ".").startswith("eidos.engine.")


def test_the_engine_imports_only_itself_and_no_server_library():
    assert _modules(), "eidos/engine has no modules"
    forbidden = {
        f"{path.relative_to(BACKEND).as_posix()}: {name}"
        for path in _modules()
        for name in _imported_names(path)
        if _is_forbidden(name)
    }

    assert not forbidden


def test_loading_the_whole_engine_loads_no_server_library():
    names = [
        ".".join(path.relative_to(BACKEND).with_suffix("").parts).removesuffix(".__init__")
        for path in _modules()
    ]
    code = (
        "import importlib, sys\n"
        f"[importlib.import_module(n) for n in {names!r}]\n"
        f"print(sorted(set({SERVER_LIBRARIES!r}) & set(sys.modules)))\n"
    )

    result = subprocess.run(
        [sys.executable, "-c", code], cwd=BACKEND, capture_output=True, text=True, check=True
    )

    assert result.stdout.strip() == "[]"
