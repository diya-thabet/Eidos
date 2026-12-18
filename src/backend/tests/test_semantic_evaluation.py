"""How the 20 questions are scored, so that a number means what the backlog says."""

from __future__ import annotations

from eidos.semantic import evaluation


def test_a_hit_is_one_of_the_last_two_parts_of_the_name_being_expected() -> None:
    assert evaluation.matches("eidos.core.queue.run_next", ["run_next"])
    assert evaluation.matches("eidos.core.queue.JobQueue.put", ["JobQueue"])
    assert not evaluation.matches("eidos.core.queue.JobQueue.put", ["eidos"])


def test_the_rank_is_where_the_first_hit_stands_within_the_first_five() -> None:
    names = ["a.x", "a.y", "a.run_next", "a.z", "a.w", "a.run_next2"]

    assert evaluation.rank_of(names, ["run_next"]) == 3
    assert evaluation.rank_of(names, ["run_next2"]) == 0  # sixth does not count
    assert evaluation.rank_of(names, ["nothing"]) == 0


def test_the_summary_counts_hits_and_reciprocal_ranks_by_kind() -> None:
    ranks = [("meaning", 1), ("meaning", 0), ("exact", 2)]

    summary = evaluation.summarise(ranks)

    assert summary.hits == 2
    assert summary.total == 3
    assert round(summary.mrr, 2) == 0.5
    assert summary.by_kind == {"meaning": "1/2", "exact": "1/1"}
