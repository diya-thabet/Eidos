"""
Vector store abstraction layer.

Provides a clean interface for storing and retrieving embeddings.
The one implementation keeps them in memory; it can be swapped
for pgvector or an in-memory store for testing.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------


@dataclass
class VectorRecord:
    """A single record stored in the vector DB."""

    id: str
    snapshot_id: str
    scope_type: str  # symbol_summary | module_summary | file_summary
    text: str  # the text that was embedded
    refs: list[dict[str, Any]] = field(
        default_factory=list
    )  # [{path, start_line, end_line, symbol_fq_name}]
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class SearchResult:
    """A single search result from vector similarity search."""

    record: VectorRecord
    score: float


# ---------------------------------------------------------------------------
# Abstract interface
# ---------------------------------------------------------------------------


class VectorStore(ABC):
    """Protocol for vector storage backends."""

    @abstractmethod
    async def ensure_collection(self, name: str, vector_size: int) -> None:
        """Create collection if it doesn't exist."""
        ...

    @abstractmethod
    async def upsert(
        self, collection: str, records: list[VectorRecord], vectors: list[list[float]]
    ) -> int:
        """Insert or update records with their embedding vectors. Returns count."""
        ...

    @abstractmethod
    async def search(
        self,
        collection: str,
        query_vector: list[float],
        limit: int = 10,
        filters: dict[str, Any] | None = None,
    ) -> list[SearchResult]:
        """Search for similar records. Returns sorted by score descending."""
        ...

    @abstractmethod
    async def delete_by_snapshot(self, collection: str, snapshot_id: str) -> int:
        """Delete all records for a snapshot. Returns count deleted."""
        ...


# ---------------------------------------------------------------------------
# In-memory implementation (for testing and when no vector DB is available)
# ---------------------------------------------------------------------------


class InMemoryVectorStore(VectorStore):
    """
    In-memory vector store for testing and development.

    Uses brute-force cosine similarity.  Not suitable for production
    but provides the same interface for integration tests.
    """

    def __init__(self) -> None:
        self._collections: dict[str, dict[str, tuple[VectorRecord, list[float]]]] = {}

    async def ensure_collection(self, name: str, vector_size: int) -> None:
        if name not in self._collections:
            self._collections[name] = {}

    async def upsert(
        self, collection: str, records: list[VectorRecord], vectors: list[list[float]]
    ) -> int:
        coll = self._collections.setdefault(collection, {})
        for record, vector in zip(records, vectors):
            coll[record.id] = (record, vector)
        return len(records)

    async def search(
        self,
        collection: str,
        query_vector: list[float],
        limit: int = 10,
        filters: dict[str, Any] | None = None,
    ) -> list[SearchResult]:
        coll = self._collections.get(collection, {})
        scored: list[tuple[float, VectorRecord]] = []
        for record, vector in coll.values():
            if filters:
                if "snapshot_id" in filters and record.snapshot_id != filters["snapshot_id"]:
                    continue
                if "scope_type" in filters and record.scope_type != filters["scope_type"]:
                    continue
            score = _cosine_similarity(query_vector, vector)
            scored.append((score, record))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [SearchResult(record=r, score=s) for s, r in scored[:limit]]

    async def delete_by_snapshot(self, collection: str, snapshot_id: str) -> int:
        coll = self._collections.get(collection, {})
        to_delete = [rid for rid, (rec, _) in coll.items() if rec.snapshot_id == snapshot_id]
        for rid in to_delete:
            del coll[rid]
        return len(to_delete)

    def count(self, collection: str) -> int:
        """Helper for tests: return the number of records."""
        return len(self._collections.get(collection, {}))


# ---------------------------------------------------------------------------
# Similarity
# ---------------------------------------------------------------------------


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two vectors."""
    if len(a) != len(b) or not a:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = sum(x * x for x in a) ** 0.5
    norm_b = sum(x * x for x in b) ** 0.5
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(dot / (norm_a * norm_b))
