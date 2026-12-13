"""Which symbol a call refers to, when several share a name."""

from __future__ import annotations

from pathlib import Path

from eidos.engine.analyze import analyze_snapshot_files
from eidos.engine.files import scan_files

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
