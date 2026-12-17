"""
A name in one language never means a symbol written in another.

Python's `import json` was linked to a `json` in a TypeScript test and showed as an unused import.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from eidos.engine.analyze import analyze_snapshot_files
from eidos.engine.files import scan_files
from eidos.engine.graph.models import EdgeType


def _targets(tmp_path: Path, files: dict[str, str], edge_type: EdgeType) -> set[str]:
    """What the edges of one kind, written in the first file, were resolved to."""
    for name, source in files.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(source, encoding="utf-8")
    graph = analyze_snapshot_files(tmp_path, scan_files(tmp_path))
    first = next(iter(files))
    return {
        edge.target_fq_name
        for edge in graph.edges
        if edge.edge_type == edge_type and edge.file_path == first
    }


# the first file calls a name that only the other one, in another language, declares
FOREIGN_CALLS = {
    "python": {"a.py": "def run():\n    helper()\n", "b.ts": "function helper() {}\n"},
    "typescript": {"a.ts": "function run() { helper(); }\n", "b.py": "def helper():\n    pass\n"},
    "java": {"A.java": "class A { void run() { helper(); } }", "b.py": "def helper():\n    pass\n"},
    "csharp": {"A.cs": "class A { void run() { helper(); } }", "b.ts": "function helper() {}\n"},
    "go": {"a.go": "package m\nfunc run() { helper() }\n", "b.py": "def helper():\n    pass\n"},
    "rust": {"a.rs": "fn run() { helper(); }\n", "b.py": "def helper():\n    pass\n"},
    "cpp": {"a.cpp": "void run() { helper(); }\n", "b.py": "def helper():\n    pass\n"},
}


@pytest.mark.parametrize("language", FOREIGN_CALLS)
def test_a_call_never_means_a_symbol_of_another_language(tmp_path, language):
    targets = _targets(tmp_path, FOREIGN_CALLS[language], EdgeType.CALLS)

    assert targets == {"helper"}


@pytest.mark.parametrize("other", ["b.ts", "lib/tools.py"])
def test_an_import_of_one_word_is_not_a_symbol_that_ends_in_it(tmp_path, other):
    declares = "function json() {}\n" if other.endswith("ts") else "def json():\n    pass\n"

    targets = _targets(tmp_path, {"a.py": "import json\n", other: declares}, EdgeType.IMPORTS)

    assert targets == {"json"}


def test_an_import_of_a_dotted_name_finds_the_class_it_names(tmp_path):
    files = {
        "A.java": "import shop.Cart;\nclass A {}",
        "Cart.java": "package shop;\npublic class Cart {}",
    }

    assert _targets(tmp_path, files, EdgeType.IMPORTS) == {"shop.Cart"}


def test_languages_that_link_together_still_do(tmp_path):
    files = {"a.cpp": "void run() { helper(); }\n", "b.c": "void helper(void) {}\n"}

    targets = _targets(tmp_path, files, EdgeType.CALLS)

    assert targets == {"b.helper"}


def test_javascript_and_typescript_link_together(tmp_path):
    files = {"a.ts": "function run() { helper(); }\n", "b.tsx": "function helper() {}\n"}

    targets = _targets(tmp_path, files, EdgeType.CALLS)

    assert targets == {"b.helper"}
