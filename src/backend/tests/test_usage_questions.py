""" "Who calls X?" is answered with the callers, from the graph, without a model."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from eidos.main import app
from eidos.reasoning.models import QuestionType
from eidos.reasoning.question_router import build_question
from eidos.reasoning.usage_questions import Usage, asked_usage
from eidos.storage.database import get_db
from eidos.storage.models import Edge, Repo, RepoSnapshot, SnapshotStatus, Symbol
from tests.conftest import create_tables, drop_tables, override_get_db, test_sessionmaker


@pytest.mark.parametrize(
    ("question", "name"),
    [
        ("Who calls redirect_to_provider?", "redirect_to_provider"),
        ("who calls escape", "escape"),
        ("What uses `Cart.add`?", "Cart.add"),
        ("Which functions call escape()?", "escape"),
        ("Where is the function escape used?", "escape"),
        ("Where is escape called from?", "escape"),
        ("Show me the callers of shop.cart.add.", "shop.cart.add"),
        ("Is escape used anywhere?", "escape"),
        ("Who is calling escape in the code?", "escape"),
    ],
)
def test_asking_who_uses_something(question: str, name: str) -> None:
    assert asked_usage(question) == Usage(name, incoming=True)


@pytest.mark.parametrize("question", ["What does pay call?", "Which functions does `pay` use?"])
def test_asking_what_something_uses(question: str) -> None:
    assert asked_usage(question) == Usage("pay", incoming=False)


@pytest.mark.parametrize(
    "question",
    [
        "What does pay do?",
        "What happens when a user calls support?",
        "Who calls escape, and why is it slow?",
        "What would break if I change escape?",
        "How is the project structured?",
        "",
    ],
)
def test_other_questions_are_left_alone(question: str) -> None:
    assert asked_usage(question) is None


def test_the_router_says_so() -> None:
    question = build_question("Who calls escape?", "s")

    assert (question.question_type, question.target_symbol) == (QuestionType.USAGE, "escape")


def _symbol(fq_name: str, kind: str = "method", parent: str | None = None) -> Symbol:
    return Symbol(
        snapshot_id="s",
        kind=kind,
        name=fq_name.rsplit(".", 1)[-1],
        fq_name=fq_name,
        file_path="shop.py",
        start_line=1,
        end_line=9,
        parent_fq_name=parent,
    )


def _edge(source: str, target: str, line: int, kind: str = "calls") -> Edge:
    return Edge(
        snapshot_id="s",
        source_fq_name=source,
        target_fq_name=target,
        edge_type=kind,
        file_path="shop.py",
        line=line,
    )


@pytest_asyncio.fixture(autouse=True)
async def shop() -> AsyncIterator[None]:
    await create_tables()
    async with test_sessionmaker() as db:
        db.add(Repo(id="r", name="shop", url="https://example.com", default_branch="main"))
        db.add(RepoSnapshot(id="s", repo_id="r", commit_sha="a", status=SnapshotStatus.completed))
        await db.flush()
        db.add_all(
            [
                _symbol("shop.escape"),
                _symbol("shop.escape_all"),
                _symbol("shop.page"),
                _symbol("shop.pay"),
                _symbol("shop.unused"),
                _symbol("shop.Cart", "class"),
                _symbol("shop.Cart.add", parent="shop.Cart"),
                _symbol("shop.Cart.total", parent="shop.Cart"),
                _symbol("shop.Order", "class"),
                _symbol("shop.Order.add", parent="shop.Order"),
                _edge("shop.page", "shop.escape", 12),
                _edge("shop.page", "shop.escape", 14),
                _edge("shop.pay", "shop.escape", 30),
                _edge("shop.page", "shop.escape_all", 15),
                _edge("shop", "shop.escape", 1, "contains"),
                _edge("shop.pay", "shop.Cart.total", 31),
                _edge("shop.Cart.add", "shop.Cart.total", 50),
                _edge("shop.page", "add", 16),
                _edge("shop.page", "shop.Order.add", 17),
            ]
        )
        await db.commit()
    yield
    await drop_tables()


async def _ask(question: str, target: str = "") -> dict[str, Any]:
    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reply = await client.post(
            "/repos/r/snapshots/s/ask", json={"question": question, "target_symbol": target}
        )
    assert reply.status_code == 200
    answer: dict[str, Any] = reply.json()
    return answer


async def test_the_callers_are_listed_with_their_lines() -> None:
    answer = await _ask("Who calls escape?")

    assert answer["question_type"] == "usage"
    assert answer["confidence"] == "high"
    assert answer["answer_text"].splitlines() == [
        "`shop.escape` is used in 3 places:",
        "",
        "- `shop.page` calls it (`shop.py:12`)",
        "- `shop.page` calls it (`shop.py:14`)",
        "- `shop.pay` calls it (`shop.py:30`)",
    ]
    assert [(e["file_path"], e["start_line"]) for e in answer["evidence"]] == [
        ("shop.py", 12),
        ("shop.py", 14),
        ("shop.py", 30),
    ]
    assert answer["related_symbols"] == ["shop.page", "shop.pay"]


async def test_using_a_class_is_using_its_methods_but_not_from_inside() -> None:
    text = (await _ask("What uses Cart?"))["answer_text"]

    assert "`shop.pay` calls `shop.Cart.total` (`shop.py:31`)" in text
    assert "shop.Cart.add" not in text


async def test_what_a_function_calls() -> None:
    text = (await _ask("What does pay call?"))["answer_text"]

    assert text.splitlines() == [
        "`shop.pay` uses 2 things:",
        "",
        "- it calls `shop.escape` (`shop.py:30`)",
        "- it calls `shop.Cart.total` (`shop.py:31`)",
    ]


async def test_nothing_found_does_not_claim_it_is_unused() -> None:
    answer = await _ask("Who calls unused?")

    assert "No use of `shop.unused` was found" in answer["answer_text"]
    assert "framework" in answer["answer_text"]
    assert answer["confidence"] == "medium"


async def test_every_symbol_of_that_name_is_answered_and_open_calls_are_counted() -> None:
    answer = await _ask("Who calls add?")

    assert "No use of `shop.Cart.add` was found" in answer["answer_text"]
    assert "`shop.Order.add` is used in 1 place:" in answer["answer_text"]
    assert "1 more call to something named `add`" in answer["answer_text"]
    assert answer["confidence"] == "medium"


async def test_a_chosen_symbol_wins_over_the_name() -> None:
    text = (await _ask("Who calls add?", target="shop.Order.add"))["answer_text"]

    assert "shop.Cart.add" not in text


async def test_an_unknown_name_is_said_to_be_unknown() -> None:
    answer = await _ask("Who calls no_such_thing?")

    assert answer["answer_text"].startswith("Nothing named `no_such_thing`")
    assert answer["confidence"] == "low"
    assert answer["evidence"] == []


async def test_a_plain_word_that_is_no_symbol_gets_the_usual_answer() -> None:
    assert (await _ask("Who uses payments?"))["question_type"] != "usage"
