"""An analysis must fail loudly when its parsing processes die, never return partial results."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import pytest

from eidos.engine import analyze as pipeline


def _die(repo_dir_str: str, file_path: str, language: str) -> None:
    """Stand in for a worker killed from outside, for example when memory runs out."""
    os._exit(1)


def _repo(tmp_path: Path, files: int) -> list[dict[str, Any]]:
    records = []
    for number in range(files):
        (tmp_path / f"m{number}.py").write_text(f"def f{number}():\n    pass\n", encoding="utf-8")
        records.append({"path": f"m{number}.py", "language": "python"})
    return records


def test_a_dead_worker_fails_the_analysis(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    records = _repo(tmp_path, 25)  # over the threshold for parallel parsing
    monkeypatch.setattr(pipeline, "_MAX_WORKERS", 2)
    monkeypatch.setattr(pipeline, "_parse_single_file", _die)

    with pytest.raises(pipeline.ParsingFailed, match="worker process stopped"):
        pipeline.analyze_snapshot_files(tmp_path, records)


def test_healthy_workers_parse_every_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    records = _repo(tmp_path, 25)
    monkeypatch.setattr(pipeline, "_MAX_WORKERS", 2)

    graph = pipeline.analyze_snapshot_files(tmp_path, records)

    assert {f"f{number}" for number in range(25)} <= {s.name for s in graph.symbols.values()}
