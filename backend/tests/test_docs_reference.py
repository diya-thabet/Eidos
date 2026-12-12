"""The generated reference pages in docs/ must match the code."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load_generator():
    spec = importlib.util.spec_from_file_location(
        "gen_reference", ROOT / "tools" / "docs" / "gen_reference.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


GENERATOR = _load_generator()


@pytest.mark.parametrize("relative", sorted(GENERATOR.PAGES))
def test_reference_page_is_current(relative):
    page = ROOT / relative
    assert page.exists(), f"{relative} is missing: run python tools/docs/gen_reference.py"
    assert page.read_text(encoding="utf-8") == GENERATOR.PAGES[relative](), (
        f"{relative} is out of date: run python tools/docs/gen_reference.py"
    )


def test_api_reference_lists_who_may_call_each_route():
    page = GENERATOR.api_reference()
    assert "| DELETE | `/repos/{repo_id}` | yes |  | write:repos | owner |" in page
    assert "| GET | `/health` | no |  |  |  |" in page
    assert "| PATCH | `/settings` | yes | superadmin |  |  |" in page
