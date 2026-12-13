"""`eidos docs`: documentation written from the code, with no server and no database."""

from __future__ import annotations

from pathlib import Path

import pytest

from eidos.cli.main import main

CODE = {
    "shop/__init__.py": "",
    "shop/cart.py": (
        "class Cart:\n    def total(self):\n        return 0\n\n\n"
        "def checkout(cart):\n    return cart.total()\n"
    ),
    "shop/main.py": "from shop.cart import Cart, checkout\n\n\ndef main():\n    checkout(Cart())\n",
}


@pytest.fixture
def project(tmp_path) -> Path:
    for name, source in CODE.items():
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(source, encoding="utf-8")
    return tmp_path


def _written(folder: Path) -> list[str]:
    return sorted(path.relative_to(folder).as_posix() for path in folder.rglob("*.md"))


def test_documents_are_written_under_a_folder_of_their_own(project, capsys):
    assert main(["docs", str(project)]) == 0

    out = project / "eidos-docs"
    written = _written(out)
    assert "README.md" in written and "ARCHITECTURE.md" in written
    assert any(name.startswith("modules/") for name in written)
    assert "Cart" in "".join((out / name).read_text(encoding="utf-8") for name in written)
    assert str(len(written)) in capsys.readouterr().out


def test_another_folder_can_be_chosen(project, tmp_path_factory):
    target = tmp_path_factory.mktemp("site") / "docs"

    assert main(["docs", str(project), "--out", str(target)]) == 0

    assert (target / "README.md").is_file()


def test_a_file_someone_wrote_is_never_overwritten(project, capsys):
    mine = project / "README.md"
    mine.write_text("my own words\n", encoding="utf-8")

    with pytest.raises(SystemExit) as refused:
        main(["docs", str(project), "--out", str(project)])

    assert refused.value.code == 2
    assert mine.read_text(encoding="utf-8") == "my own words\n"
    assert "README.md" in capsys.readouterr().err
    assert _written(project) == ["README.md"]  # nothing else was written either


def test_running_again_replaces_what_it_wrote(project):
    assert main(["docs", str(project)]) == 0
    assert main(["docs", str(project)]) == 0


def test_what_it_writes_passes_its_own_check(project, capsys):
    main(["docs", str(project)])
    capsys.readouterr()

    assert main(["check", str(project)]) == 0, capsys.readouterr().out


def test_the_page_of_a_module_that_is_gone_is_removed(project):
    main(["docs", str(project)])
    gone = project / "eidos-docs" / "modules" / "shop.cart.md"
    assert gone.is_file()
    (project / "shop" / "cart.py").unlink()
    mine = project / "eidos-docs" / "modules" / "notes.md"
    mine.write_text("keep me\n", encoding="utf-8")

    assert main(["docs", str(project)]) == 0

    assert not gone.exists()
    assert mine.read_text(encoding="utf-8") == "keep me\n"
