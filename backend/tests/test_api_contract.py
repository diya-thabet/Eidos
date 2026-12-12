"""The HTTP API must not change by accident, for example while the code is being reorganised.

If a change is intended, run `python -m tests.api_contract` from `backend/` and commit the result.
"""

from __future__ import annotations

from tests import api_contract


def test_api_matches_the_recorded_contract() -> None:
    assert api_contract.current() == api_contract.recorded(), (
        "the API changed: if that is intended, run python -m tests.api_contract"
    )


def test_the_record_covers_requests_and_responses() -> None:
    """Guard against an empty or hollow record, which would match anything hollow."""
    record = api_contract.recorded()
    assert len(record["operations"]) > 130
    create = record["operations"]["POST /repos"]
    assert create["body"] == "application/json: RepoCreate"
    assert create["responses"]["201"] == "application/json: RepoOut"
    assert record["schemas"]["RepoCreate"]["url"] == "string, required"


def test_no_schema_name_depends_on_where_the_code_lives() -> None:
    assert not [name for name in api_contract.recorded()["schemas"] if "__" in name]
