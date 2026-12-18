"""The model that turns text into vectors, run on the CPU. Optional: `pip install ".[semantic]"`."""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Protocol

from eidos.core.config import settings

logger = logging.getLogger(__name__)


class SemanticUnavailable(RuntimeError):
    """The model cannot be used here: the extra is not installed, or it could not be loaded."""


class Named(Protocol):
    model: str


class ModelName:
    """A model's name, for counting what is done without loading it."""

    def __init__(self, model: str) -> None:
        self.model = model


class Embedder(Named, Protocol):
    """Blocking (it computes): call it from a thread."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class FastembedEmbedder:
    """`fastembed` runs ONNX models without PyTorch. The model is downloaded on first use."""

    def __init__(self, model: str, cache_dir: str) -> None:
        try:
            from fastembed import TextEmbedding
        except ImportError as error:
            raise SemanticUnavailable('install the extra: pip install ".[semantic]"') from error
        self.model = model
        self._model = TextEmbedding(model, cache_dir=cache_dir)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [[float(x) for x in vector] for vector in self._model.embed(texts, batch_size=16)]

    def embed_query(self, text: str) -> list[float]:
        return [float(x) for x in next(iter(self._model.query_embed([text])))]


@lru_cache(maxsize=1)
def get_embedder() -> Embedder | None:
    """The model, or `None` when search by meaning is off or cannot run. Slow the first time."""
    if not settings.semantic_search:
        return None
    try:
        return FastembedEmbedder(settings.semantic_model, settings.models_dir)
    except Exception as error:
        logger.warning("Search by meaning is off: %s", error)
        return None
