"""Which symbol a call refers to, when several share a name."""

from __future__ import annotations

from pathlib import Path

import pytest

from eidos.engine.analyze import analyze_snapshot_files
from eidos.engine.files import scan_files
from eidos.engine.graph.models import EdgeType

PYTHON = """
def escape(s):
    return s


class Markup:
    @classmethod
    def escape(cls, s):
        return escape(s)

    def join(self, s):
        return self.escape(s)


def render(s):
    return escape(s)
"""


def _callers(tmp_path: Path, files: dict[str, str], target: str) -> list[str]:
    for name, source in files.items():
        (tmp_path / name).write_text(source, encoding="utf-8")
    graph = analyze_snapshot_files(tmp_path, scan_files(tmp_path))
    return sorted(graph.get_callers(target))


def test_a_plain_python_call_means_the_function_not_a_method(tmp_path):
    callers = _callers(tmp_path, {"m.py": PYTHON}, "m.escape")

    assert callers == ["m.Markup.escape", "m.render"]


def test_a_call_on_self_means_the_method_of_the_class(tmp_path):
    callers = _callers(tmp_path, {"m.py": PYTHON}, "m.Markup.escape")

    assert callers == ["m.Markup.join"]


def test_a_plain_python_call_is_not_attributed_to_a_method(tmp_path):
    files = {"m.py": "class A:\n    def send(self):\n        pass\n\ndef go():\n    send()\n"}

    assert _callers(tmp_path, files, "m.A.send") == []


def test_two_functions_of_one_name_prefer_the_one_in_the_same_file(tmp_path):
    files = {
        "a.py": "def load():\n    pass\n\ndef go():\n    load()\n",
        "b.py": "def load():\n    pass\n",
    }

    assert _callers(tmp_path, files, "a.load") == ["a.go"]


def test_a_java_call_without_a_receiver_means_the_method_of_its_own_class(tmp_path):
    files = {
        "A.java": "class A { void save() {} void run() { save(); } }",
        "B.java": "class B { void save() {} }",
    }

    assert _callers(tmp_path, files, "A.save") == ["A.run"]


def _targets(tmp_path: Path, file: str, source: str) -> set[str]:
    """What the calls made inside `run` were resolved to."""
    (tmp_path / file).write_text(source, encoding="utf-8")
    graph = analyze_snapshot_files(tmp_path, scan_files(tmp_path))
    return {
        edge.target_fq_name
        for edge in graph.edges
        if edge.edge_type == EdgeType.CALLS and edge.source_fq_name.endswith("run")
    }


# `save` is called on another object: it must not be taken for the caller's own method
ON_ANOTHER_OBJECT = {
    "B.java": "class A { void save(){} void run(B b){ b.save(); } } class B { void save(){} }",
    "B.cs": "class A { void save(){} void run(B b){ b.save(); } } class B { void save(){} }",
    "b.ts": "class A { save() {} run(b: B) { b.save(); } }\nclass B { save() {} }",
    "b.cpp": "class A { void save(){} void run(B* b){ b->save(); } };\nclass B { void save(){} };",
}

ON_ITSELF = {
    "a.ts": "class A { save() {} run() { this.save(); } }\nclass B { save() {} }",
    "A.cs": "class A { void save(){} void run(){ this.save(); } } class B { void save(){} }",
    "a.cpp": "class A { void save(){} void run(){ this->save(); } };\nclass B { void save(){} };",
    "a.rs": "struct A; impl A { fn save(&self){} fn run(&self){ self.save(); } }\n"
    "struct B; impl B { fn save(&self){} }",
}

# in these languages a call by name alone cannot mean a method
PLAIN = {
    "a.ts": "function save() {}\nclass A { save() {} run() { save(); } }",
    "a.go": "package m\nfunc save() {}\ntype A struct{}\nfunc (a A) save2() {}\n"
    "func (a A) run() { save() }\n",
    "a.rs": "fn save() {}\nstruct A; impl A { fn save(&self){} fn run(&self){ save(); } }",
}


@pytest.mark.parametrize("file", ON_ANOTHER_OBJECT)
def test_a_call_on_another_object_is_not_the_callers_own_method(tmp_path, file):
    targets = _targets(tmp_path, file, ON_ANOTHER_OBJECT[file])

    assert not [target for target in targets if target.endswith("A.save")], targets


@pytest.mark.parametrize("file", ON_ITSELF)
def test_a_call_on_itself_is_the_method_of_its_own_class(tmp_path, file):
    targets = _targets(tmp_path, file, ON_ITSELF[file])

    assert any(target.endswith("A.save") for target in targets), targets


@pytest.mark.parametrize("file", PLAIN)
def test_a_plain_call_means_the_function_where_methods_need_a_receiver(tmp_path, file):
    targets = _targets(tmp_path, file, PLAIN[file])

    assert any(target.endswith("save") for target in targets), targets
    assert not [target for target in targets if target.endswith("A.save")], targets


def _resolved(tmp_path: Path, files: dict[str, str]) -> list[str]:
    """What the calls made inside `run` resolved to, among the symbols of the folder."""
    for name, source in files.items():
        (tmp_path / name).write_text(source, encoding="utf-8")
    graph = analyze_snapshot_files(tmp_path, scan_files(tmp_path))
    return sorted(
        edge.target_fq_name
        for edge in graph.edges
        if edge.edge_type == EdgeType.CALLS
        and edge.source_fq_name.endswith("run")
        and edge.target_fq_name in graph.symbols
    )


def test_a_call_on_an_object_is_not_a_function_that_happens_to_share_the_name(tmp_path):
    files = {
        "lib.py": "def run(stream):\n    stream.write('x')\n",
        "example.py": "def write():\n    pass\n",
    }

    assert _resolved(tmp_path, files) == []


def test_a_call_on_an_object_is_left_open_when_several_methods_could_be_meant(tmp_path):
    files = {
        "m.py": "class A:\n    def save(self):\n        pass\n\n\n"
        "class B:\n    def save(self):\n        pass\n\n\n"
        "def run(store):\n    store.save()\n"
    }

    assert _resolved(tmp_path, files) == []


def test_a_call_on_an_object_with_one_possible_method_is_that_method(tmp_path):
    files = {
        "m.py": (
            "class A:\n    def save(self):\n        pass\n\n\ndef run(store):\n    store.save()\n"
        )
    }

    assert _resolved(tmp_path, files) == ["m.A.save"]


def test_the_name_of_a_module_or_class_picks_among_them(tmp_path):
    files = {
        "text.py": "def clean():\n    pass\n",
        "data.py": "def clean():\n    pass\n\n\nclass Row:\n    def clean(self):\n        pass\n",
        "m.py": (
            "import text\nfrom data import Row\n\n\n"
            "def run():\n    text.clean()\n    Row.clean(None)\n"
        ),
    }

    assert _resolved(tmp_path, files) == ["data.Row.clean", "text.clean"]


def test_a_builtin_is_not_a_function_of_the_same_name_in_another_file(tmp_path):
    files = {
        "lib.py": "def run(path):\n    open(path)\n",
        "example.py": "def open():\n    pass\n",
    }

    assert _resolved(tmp_path, files) == []


def test_a_builtin_name_defined_in_the_same_file_is_that_definition(tmp_path):
    files = {"lib.py": "def open(path):\n    pass\n\n\ndef run(path):\n    open(path)\n"}

    assert _resolved(tmp_path, files) == ["lib.open"]


# our own module under a name of the caller's choosing
THROUGH_AN_ALIAS = {
    "python": {
        "shop/cart.py": "def empty_cart():\n    pass\n",
        "m.py": "import shop.cart as c\n\n\ndef run():\n    c.empty_cart()\n",
    },
    "python-from": {
        "shop/cart.py": "def empty_cart():\n    pass\n",
        "m.py": "from shop import cart as c\n\n\ndef run():\n    c.empty_cart()\n",
    },
    "typescript": {
        "utils.ts": "export function empty_cart() {}\n",
        "m.ts": "import * as u from './utils'\nfunction run() { u.empty_cart() }\n",
    },
    "go": {
        "cart/c.go": "package cart\nfunc empty_cart() {}\n",
        "m.go": 'package main\nimport h "x/cart"\nfunc run() { h.empty_cart() }\n',
    },
}

# a library's function, while the folder has exactly one method of that name
INTO_A_LIBRARY = {
    "a.rs": "struct A; impl A { fn new() -> A { A } }\nfn run() { let v = Vec::new(); }\n",
    "a.cpp": "class A { void sort(){} };\nvoid run(){ std::sort(a, b); }\n",
    "a.ts": "class A { log() {} }\nfunction run() { console.log(1) }\n",
    "a.go": 'package m\nimport "fmt"\ntype A struct{}\nfunc (a A) Println() {}\n'
    "func run() { fmt.Println(1) }\n",
    "A.cs": "class A { void WriteLine(){} } class B { void run(){ Console.WriteLine(1); } }",
    "a.py": "import json\n\n\nclass A:\n    def loads(self):\n        pass\n\n\n"
    "def run():\n    json.loads('1')\n",
}


@pytest.mark.parametrize("language", THROUGH_AN_ALIAS)
def test_a_call_through_an_import_alias_is_followed(tmp_path, language):
    for name, source in THROUGH_AN_ALIAS[language].items():
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text(source, encoding="utf-8")
    graph = analyze_snapshot_files(tmp_path, scan_files(tmp_path))

    targets = [e.target_fq_name for e in graph.edges if e.source_fq_name.endswith("run")]

    assert any(t in graph.symbols and t.endswith("empty_cart") for t in targets), targets


@pytest.mark.parametrize("file", INTO_A_LIBRARY)
def test_a_call_into_a_library_is_not_one_of_our_methods(tmp_path, file):
    assert _resolved(tmp_path, {file: INTO_A_LIBRARY[file]}) == []
