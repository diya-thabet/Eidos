"""A word list in place of the model, so tests never download one."""

from __future__ import annotations

_TOPICS = {
    "queue": ("queue", "waiting"),
    "payment": ("payment", "invoice"),
    "email": ("email", "mail"),
}


class FakeEmbedder:
    """A word list in place of a model: a text lands on the axis of each topic it mentions."""

    def __init__(self, model: str = "fake-1") -> None:
        self.model = model

    def _vector(self, text: str) -> list[float]:
        vector = [0.0] * 768
        for axis, words in enumerate(_TOPICS.values()):
            if any(word in text.lower() for word in words):
                vector[axis] = 1.0
        if not any(vector):
            vector[767] = 1.0
        return vector

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)
