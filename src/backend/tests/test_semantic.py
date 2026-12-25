"""Search by meaning (ADR 0004): what is embedded, how it is stored, found and kept up to date."""

from __future__ import annotations

import pytest
from sqlalchemy import delete, func, select

from eidos.semantic import document, service
from eidos.storage.models import (
    RepoSnapshot,
    SnapshotStatus,
    Symbol,
    SymbolEmbedding,
)
from tests.conftest import add_snapshots, drop_tables, test_sessionmaker
from tests.fake_embedder import FakeEmbedder


@pytest.fixture(autouse=True)
async def clean_tables():
    await drop_tables()
    yield
    await drop_tables()


async def _symbols(snapshot_id: str, *names: tuple[str, str], kind: str = "method") -> None:
    """Symbols `(fq_name, source)` in a completed snapshot."""
    async with test_sessionmaker() as db:
        for fq_name, source in names:
            db.add(
                Symbol(
                    snapshot_id=snapshot_id,
                    kind=kind,
                    name=fq_name.split(".")[-1],
                    fq_name=fq_name,
                    file_path=fq_name.replace(".", "/") + ".py",
                    start_line=1,
                    end_line=9,
                    source_code=source,
                )
            )
        snapshot = await db.get(RepoSnapshot, snapshot_id)
        snapshot.status = SnapshotStatus.completed
        await db.commit()


async def _embed_all(embedder: FakeEmbedder, batch: int = 64) -> int:
    steps = 0
    while True:
        async with test_sessionmaker() as db:
            if not await service.embed_step(db, embedder, batch):
                return steps
        steps += 1


class TestDocument:
    def test_a_name_is_split_into_its_words(self) -> None:
        text = document.symbol_document("JobQueue", "eidos.core.job_queue.JobQueue", "")

        assert text.splitlines()[:2] == ["Job Queue", "eidos core job queue Job Queue"]

    def test_the_first_twenty_lines_of_the_source_follow(self) -> None:
        source = "\n".join(f"line {n}" for n in range(1, 40))

        text = document.symbol_document("run", "a.run", source)

        assert "line 20" in text
        assert "line 21" not in text

    def test_a_long_document_is_cut_at_1500_characters(self) -> None:
        text = document.symbol_document("run", "a.run", "x" * 5000)

        assert len(text) == 1500

    @pytest.mark.parametrize(
        ("fq_name", "is_test"),
        [
            ("eidos.tests.test_queue.test_one", True),
            ("web.components.card.test.render", True),
            ("eidos.core.queue.run_next", False),
            ("eidos.core.latest.value", False),
        ],
    )
    def test_test_code_is_recognised(self, fq_name: str, is_test: bool) -> None:
        assert document.is_test(fq_name) is is_test


class TestEmbedding:
    async def test_every_symbol_of_a_finished_snapshot_is_embedded(self) -> None:
        await add_snapshots("s1")
        await _symbols("s1", ("a.queue", "waiting jobs"), ("a.pay", "payment"), ("a.mail", "email"))

        await _embed_all(FakeEmbedder())

        async with test_sessionmaker() as db:
            assert await db.scalar(select(func.count()).select_from(SymbolEmbedding)) == 3
            assert (await db.get(RepoSnapshot, "s1")).semantic_model == "fake-1"

    async def test_test_code_is_left_out(self) -> None:
        await add_snapshots("s1")
        await _symbols("s1", ("a.queue", "waiting"), ("a.tests.test_queue.test_it", "waiting"))

        await _embed_all(FakeEmbedder())

        async with test_sessionmaker() as db:
            assert await db.scalar(select(func.count()).select_from(SymbolEmbedding)) == 1

    async def test_a_snapshot_that_is_not_finished_waits(self) -> None:
        await add_snapshots("s1")
        await _symbols("s1", ("a.queue", "waiting"))
        async with test_sessionmaker() as db:
            (await db.get(RepoSnapshot, "s1")).status = SnapshotStatus.running
            await db.commit()

        assert await _embed_all(FakeEmbedder()) == 0

    async def test_work_goes_in_batches_and_each_is_kept(self) -> None:
        await add_snapshots("s1")
        await _symbols("s1", *[(f"a.f{n}", "waiting") for n in range(5)])

        async with test_sessionmaker() as db:
            assert await service.embed_step(db, FakeEmbedder(), 2)
        async with test_sessionmaker() as db:
            assert await db.scalar(select(func.count()).select_from(SymbolEmbedding)) == 2
            assert (await db.get(RepoSnapshot, "s1")).semantic_model is None

        assert await _embed_all(FakeEmbedder(), 2) == 2
        async with test_sessionmaker() as db:
            assert (await db.get(RepoSnapshot, "s1")).semantic_model == "fake-1"

    async def test_one_named_snapshot_can_be_done_alone(self) -> None:
        await add_snapshots("s1", "s2")
        await _symbols("s1", ("a.queue", "waiting"))
        await _symbols("s2", ("b.queue", "waiting"))

        async with test_sessionmaker() as db:
            while await service.embed_step(db, FakeEmbedder(), only="s2"):
                pass

        async with test_sessionmaker() as db:
            assert (await db.get(RepoSnapshot, "s1")).semantic_model is None
            assert (await db.get(RepoSnapshot, "s2")).semantic_model == "fake-1"

    async def test_a_snapshot_already_done_is_left_alone(self) -> None:
        await add_snapshots("s1")
        await _symbols("s1", ("a.queue", "waiting"))
        await _embed_all(FakeEmbedder())

        assert await _embed_all(FakeEmbedder()) == 0

    async def test_a_new_model_replaces_the_old_vectors(self) -> None:
        await add_snapshots("s1")
        await _symbols("s1", ("a.queue", "waiting"))
        await _embed_all(FakeEmbedder("fake-1"))

        await _embed_all(FakeEmbedder("fake-2"))

        async with test_sessionmaker() as db:
            models = list(await db.scalars(select(SymbolEmbedding.model)))
            assert models == ["fake-2"]
            assert (await db.get(RepoSnapshot, "s1")).semantic_model == "fake-2"

    async def test_vectors_go_with_their_snapshot(self) -> None:
        await add_snapshots("s1")
        await _symbols("s1", ("a.queue", "waiting"))
        await _embed_all(FakeEmbedder())

        async with test_sessionmaker() as db:
            await db.execute(delete(RepoSnapshot).where(RepoSnapshot.id == "s1"))
            await db.commit()
            assert await db.scalar(select(func.count()).select_from(SymbolEmbedding)) == 0


class TestFinding:
    async def _ready(self) -> None:
        await add_snapshots("s1", "s2")
        await _symbols(
            "s1",
            ("a.dispatch", "put the job in the waiting line"),
            ("a.charge", "take the payment"),
            ("a.notify", "send an email"),
        )
        await _symbols("s2", ("b.pending", "waiting"))
        await _embed_all(FakeEmbedder())

    async def test_a_question_finds_what_it_means_not_what_it_shares_words_with(self) -> None:
        await self._ready()

        async with test_sessionmaker() as db:
            found = await service.find(db, "s1", FakeEmbedder(), "what is waiting to run?", 5)

        assert found[0].fq_name == "a.dispatch"

    async def test_a_symbol_named_like_the_question_comes_first(self) -> None:
        await self._ready()

        async with test_sessionmaker() as db:
            found = await service.find(db, "s1", FakeEmbedder(), "charge", 5)

        assert found[0].fq_name == "a.charge"
        assert len({each.fq_name for each in found}) == len(found)

    async def test_another_snapshot_is_never_searched(self) -> None:
        await self._ready()

        async with test_sessionmaker() as db:
            found = await service.find(db, "s1", FakeEmbedder(), "waiting", 10)

        assert "b.pending" not in [each.fq_name for each in found]

    async def test_the_number_of_results_is_limited(self) -> None:
        await self._ready()

        async with test_sessionmaker() as db:
            found = await service.find(db, "s1", FakeEmbedder(), "waiting", 2)

        assert len(found) == 2


class TestStatus:
    async def test_without_a_model_it_is_unavailable(self) -> None:
        await add_snapshots("s1")

        async with test_sessionmaker() as db:
            assert (await service.status(db, "s1", None)).state == "unavailable"

    async def test_while_vectors_are_made_it_says_how_far(self) -> None:
        await add_snapshots("s1")
        await _symbols("s1", *[(f"a.f{n}", "waiting") for n in range(4)])
        async with test_sessionmaker() as db:
            await service.embed_step(db, FakeEmbedder(), 3)

        async with test_sessionmaker() as db:
            state = await service.status(db, "s1", FakeEmbedder())

        assert (state.state, state.done, state.total) == ("preparing", 3, 4)

    async def test_when_every_symbol_has_a_vector_it_is_ready(self) -> None:
        await add_snapshots("s1")
        await _symbols("s1", ("a.queue", "waiting"))
        await _embed_all(FakeEmbedder())

        async with test_sessionmaker() as db:
            state = await service.status(db, "s1", FakeEmbedder())

        assert (state.state, state.done, state.total) == ("ready", 1, 1)

    async def test_a_snapshot_embedded_by_another_model_is_preparing_again(self) -> None:
        await add_snapshots("s1")
        await _symbols("s1", ("a.queue", "waiting"))
        await _embed_all(FakeEmbedder("fake-1"))

        async with test_sessionmaker() as db:
            state = await service.status(db, "s1", FakeEmbedder("fake-2"))

        assert state.state == "preparing"


async def test_a_snapshot_that_does_not_exist_has_nothing_to_embed() -> None:
    async with test_sessionmaker() as db:
        assert (await service.status(db, "none", FakeEmbedder())).total == 0


class TestWorker:
    async def test_with_nothing_to_analyse_the_worker_makes_vectors(self) -> None:
        import asyncio

        from eidos import worker

        stop = asyncio.Event()
        calls: list[int] = []

        async def embed() -> bool:
            calls.append(1)
            stop.set()
            return True

        async def never(_: str) -> None:
            raise AssertionError("nothing is waiting")

        await asyncio.wait_for(worker.work(stop, never, idle_seconds=0.05, spare=embed), 10)

        assert calls == [1]

    async def test_an_analysis_that_is_waiting_goes_before_vectors(self) -> None:
        import asyncio

        from eidos import worker

        await add_snapshots("s1")
        stop = asyncio.Event()

        async def analyse(snapshot_id: str) -> None:
            async with test_sessionmaker() as db:
                (await db.get(RepoSnapshot, snapshot_id)).status = SnapshotStatus.completed
                await db.commit()
            stop.set()

        async def embed() -> bool:
            raise AssertionError("an analysis was waiting")

        await asyncio.wait_for(worker.work(stop, analyse, idle_seconds=0.05, spare=embed), 10)

    async def test_a_failing_step_does_not_end_the_worker(self) -> None:
        import asyncio

        from eidos import worker

        stop = asyncio.Event()
        calls: list[int] = []

        async def embed() -> bool:
            calls.append(1)
            if len(calls) == 1:
                raise ConnectionError("the database is away")
            stop.set()
            return False

        async def never(_: str) -> None:
            raise AssertionError("nothing is waiting")

        await asyncio.wait_for(worker.work(stop, never, idle_seconds=0.05, spare=embed), 10)

        assert len(calls) == 2


class TestStep:
    async def test_with_the_search_off_nothing_is_made(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from eidos.semantic import step

        monkeypatch.setattr(step, "get_embedder", lambda: None)
        await add_snapshots("s1")
        await _symbols("s1", ("a.queue", "waiting"))

        assert await step.embed_some() is False
        async with test_sessionmaker() as db:
            assert await db.scalar(select(func.count()).select_from(SymbolEmbedding)) == 0

    async def test_with_the_search_on_a_batch_is_made(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from eidos.semantic import step

        monkeypatch.setattr(step, "get_embedder", lambda: FakeEmbedder())
        await add_snapshots("s1")
        await _symbols("s1", ("a.queue", "waiting"))

        assert await step.embed_some() is True
        async with test_sessionmaker() as db:
            assert await db.scalar(select(func.count()).select_from(SymbolEmbedding)) == 1


class TestAsk:
    async def _question(self, text: str):
        from eidos.reasoning.models import Question, QuestionType
        from eidos.reasoning.retriever import retrieve_context

        question = Question(text=text, snapshot_id="s1", question_type=QuestionType.GENERAL)
        async with test_sessionmaker() as db:
            return question, await retrieve_context(db, question)

    async def _ready(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from eidos.core.config import settings
        from eidos.semantic import lookup

        monkeypatch.setattr(settings, "semantic_search", True)
        monkeypatch.setattr(settings, "semantic_model", "fake-1")
        monkeypatch.setattr(lookup, "get_embedder", lambda: FakeEmbedder())
        await add_snapshots("s1")
        await _symbols(
            "s1",
            ("a.charge", "take the payment"),
            ("a.dispatch", "put the job in the waiting line"),
        )
        await _embed_all(FakeEmbedder())

    async def test_a_question_is_answered_from_what_the_code_means(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        await self._ready(monkeypatch)

        question, context = await self._question("What is waiting to run?")

        assert context.symbols[0]["fq_name"] == "a.dispatch"
        assert question.target_symbol == "a.dispatch"

    async def test_without_vectors_it_is_as_before(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from eidos.core.config import settings

        monkeypatch.setattr(settings, "semantic_search", False)
        await add_snapshots("s1")
        await _symbols("s1", ("a.charge", "take the payment"), ("a.dispatch", "waiting"))

        _, context = await self._question("What does charge do?")

        assert [s["fq_name"] for s in context.symbols] == ["a.charge"]

    async def test_a_symbol_found_by_words_and_by_meaning_is_listed_once(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        await self._ready(monkeypatch)

        _, context = await self._question("What does dispatch do with a waiting job?")

        names = [s["fq_name"] for s in context.symbols]
        assert names.count("a.dispatch") == 1
