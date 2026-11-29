"""Contract for an optional, future offline backend over authorized fragments."""

from collections.abc import Sequence
from typing import Literal, Protocol


class EmbeddingBackend(Protocol):
    model: str
    revision: str
    dimensions: int
    metric: Literal["cosine", "dot"]

    def embed(self, texts: Sequence[str], /) -> Sequence[Sequence[float]]:
        """Return one finite vector per input in input order without remote calls."""
        ...
