"""`eidos check`: is what the documentation says about the code true?

The rule behind every case: "false" fails someone's build, so it is said only when certain.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from eidos.cli.main import main
from eidos.engine.check import check_documents

CODE = {
    "src/shop/__init__.py": "",
    "src/shop/cart.py": """import json


class Cart:
    def add(self, item):
        self.total_price()
        return json.dumps(item)

    def total_price(self):
        return 0


def empty_cart():
    print(Cart())
""",
    "web/app.kt": "fun renderPage() {}\n",
    "src/shop/gift.py": "from shop.cart import Cart\n\n\nclass Gift(Cart):\n    pass\n",
}


def _check(tmp_path: Path, document: str) -> dict[str, str]:
    """Verdict for each claim found in `document`."""
    for name, text in {**CODE, "README.md": document}.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    results = check_documents(tmp_path, [tmp_path / "README.md"])
    return {result.claim: result.verdict for result in results}


@pytest.mark.parametrize(
    "claim",
    [
        "src/shop/cart.py",
        "shop/cart.py",  # written relative to src/
        "shop/",
        "cart.py",
        "Cart.add()",
        "shop.cart.empty_cart()",
        "empty_cart()",
        "shop.cart",  # a module, not a symbol
    ],
)
def test_what_exists_is_true(tmp_path, claim):
    assert _check(tmp_path, f"See `{claim}`.\n") == {claim: "true"}


@pytest.mark.parametrize(
    "claim",
    [
        "shop/checkout.py",
        "checkout.py",
        "shop/payments/",
        "apply_discount()",
        "Cart.remove_item()",
        "shop.cart.apply_discount()",
    ],
)
def test_what_is_certainly_missing_is_false(tmp_path, claim):
    assert _check(tmp_path, f"See `{claim}`.\n") == {claim: "false"}


@pytest.mark.parametrize(
    "claim",
    [
        "print()",  # used in the code, defined elsewhere
        "json.dumps()",
        "renderPage()",  # a language Eidos does not parse
        "shop.settings.debug",  # could be an attribute
        "Cart.renderPage()",  # a member can be declared in another file
        "Gift.no_such_method()",  # it may be inherited
        "stdint.h",  # a system header
        "sys/types.h",
        "assert()",  # one plain word may come from any library
        "sorted()",
        "json.loads()",  # someone else's module
        "os.makedirs()",
        "Cart.toString()",  # every class of some languages has it
        "Cart.__eq__()",
    ],
)
def test_what_cannot_be_settled_is_not_called_false(tmp_path, claim):
    assert _check(tmp_path, f"See `{claim}`.\n") == {claim: "unverified"}


@pytest.mark.parametrize(
    "span",
    [
        "id",
        "/repos/{repo_id}",
        "https://example.com/a.py",
        "EIDOS_DATABASE_URL",
        "tests/test_<language>.py",
        "*/migrations/*",
        "pip install -e .",
        "package.json",  # a kind of file, not necessarily one of ours
        "--json",
        "plans/YYYY-MM-DD-issue-NNN.md",  # a pattern for a name
        ".py",  # a kind of file
        "?limit=50&file_path=main.py",
        "kind=class&path=a.py",
    ],
)
def test_other_text_in_backticks_is_not_a_claim(tmp_path, span):
    assert _check(tmp_path, f"See `{span}`.\n") == {}


def test_fenced_examples_and_ignored_lines_are_left_alone(tmp_path):
    document = (
        "```python\n`gone()`\n```\n~~~\n`missing.py`\n~~~\n`planned.py` <!-- eidos: ignore -->\n"
    )

    assert _check(tmp_path, document) == {}


def test_a_call_in_the_graph_is_true(tmp_path):
    results = _check(tmp_path, "`Cart.add()` calls `Cart.total_price()`.\n")

    assert results["Cart.add() calls Cart.total_price()"] == "true"


def test_a_call_the_graph_does_not_show_is_never_called_false(tmp_path):
    results = _check(tmp_path, "`empty_cart()` calls `Cart.total_price()`.\n")

    assert results["empty_cart() calls Cart.total_price()"] == "unverified"


def test_the_command_fails_and_names_the_line(tmp_path, capsys):
    _check(tmp_path, "# Shop\n\nRun `apply_discount()` first.\n")

    assert main(["check", str(tmp_path)]) == 1
    assert "README.md:3" in capsys.readouterr().out


def test_the_command_succeeds_when_nothing_is_false(tmp_path, capsys):
    _check(tmp_path, "`Cart.add()` is in `shop/cart.py`, next to `print()`.\n")

    assert main(["check", str(tmp_path)]) == 0
    assert "2 true, 0 false, 1 not verifiable" in capsys.readouterr().out


def test_the_evidence_of_a_true_symbol_is_its_line(tmp_path):
    _check(tmp_path, "`empty_cart()`\n")

    result = check_documents(tmp_path, [tmp_path / "README.md"])[0]

    assert result.evidence == "src/shop/cart.py:13"


def test_an_excluded_document_is_not_read(tmp_path, capsys):
    _check(tmp_path, "fine\n")
    old = tmp_path / "docs" / "archive" / "old.md"
    old.parent.mkdir(parents=True)
    old.write_text("`gone()`\n", encoding="utf-8")

    assert main(["check", str(tmp_path), "--exclude", "docs/archive/*"]) == 0


def test_a_changelog_tells_history_so_it_is_read_only_when_asked_for(tmp_path, capsys):
    _check(tmp_path, "fine\n")
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text("Added `removed.py`.\n", encoding="utf-8")

    assert main(["check", str(tmp_path)]) == 0
    assert main(["check", str(tmp_path), "--doc", str(changelog)]) == 1


def test_a_span_with_two_backticks_is_not_a_claim(tmp_path):
    assert _check(tmp_path, "Write `` `gone()` calls `lost()` `` like this.\n") == {}


@pytest.mark.parametrize(
    "name", ["UPGRADING.md", "MIGRATION.md", "NEWS.md", "UPGRADE_GUIDE_V2.md", "v2-migration.md"]
)
def test_documents_about_what_changed_are_read_only_when_asked_for(tmp_path, name):
    _check(tmp_path, "fine\n")
    (tmp_path / name).write_text("Replaces `removed.py`.\n", encoding="utf-8")

    assert main(["check", str(tmp_path)]) == 0


def test_in_a_git_repository_an_ignored_file_is_neither_true_nor_false(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / ".gitignore").write_text("local/\n", encoding="utf-8")
    (tmp_path / "local").mkdir()
    (tmp_path / "local" / "secret.py").write_text("x = 1\n", encoding="utf-8")

    # a fresh checkout does not have it: the same answer on every machine
    results = _check(tmp_path, "`local/secret.py` and `local/other.py`\n")

    assert results == {"local/secret.py": "unverified", "local/other.py": "unverified"}
