"""Runs the fixed questions through the product's search by meaning and scores them.

    cd src/backend
    EIDOS_SEMANTIC_SEARCH=true EIDOS_MODELS_DIR=<folder> EIDOS_DATABASE_URL=... \
        python ../../tools/eval/search_by_meaning.py <snapshot id>

Downloads the model on first use. Exits 1 below the pass mark (11 of 20, fixed on 2026-12-17 before any
model was tried). Do not tune the text that is embedded to raise the score: add questions that were not
used for tuning instead.
"""

from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path

from eidos.semantic import evaluation, service
from eidos.semantic.embedder import get_embedder
from eidos.storage import database

QUESTIONS = Path(__file__).with_name("semantic_questions.json")
PASS_MARK = 11


async def run(snapshot_id: str) -> int:
    embedder = get_embedder()
    if embedder is None:
        print("search by meaning is off here: set EIDOS_SEMANTIC_SEARCH=true and install the extra")
        return 2
    started = time.time()
    steps = 0
    while True:
        async with database.async_session() as db:
            if not await service.embed_step(db, embedder, only=snapshot_id):
                break
        steps += 1
        print(f"\r{steps} batches after {time.time() - started:.0f}s", end="", flush=True)
    print()
    ranks: list[tuple[str, int]] = []
    async with database.async_session() as db:
        for item in json.loads(QUESTIONS.read_text(encoding="utf-8"))["questions"]:
            found = await service.find(db, snapshot_id, embedder, item["q"], evaluation.TOP)
            rank = evaluation.rank_of([each.fq_name for each in found], item["expect"])
            ranks.append((item["kind"], rank))
            print(f"{rank} {item['q'][:70]:70} {[each.fq_name.split('.')[-1] for each in found[:3]]}")
    summary = evaluation.summarise(ranks)
    print(f"hit@5 {summary.hits}/{summary.total}  MRR {summary.mrr:.2f}  {summary.by_kind}")
    await database.engine.dispose()
    return 0 if summary.hits >= PASS_MARK else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(run(sys.argv[1])))
