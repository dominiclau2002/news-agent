"""Vector store interface. No vector database or embedding library imports here.

Implementations: `qdrant.py` (embedded Qdrant, first) and later `pgvector.py`. Every
implementation passes the contract tests in `tests/test_vector_store.py`.
"""

from collections.abc import Mapping, Sequence
from typing import Protocol, Self

from pydantic import BaseModel, Field, model_validator

type MetadataValue = str | int | float | bool

# COMPLIANCE.md RET-4: the store keeps a headline at most, never an article excerpt. Excerpts are
# capped at 1,000 characters (ING-1), so this cap also stops an excerpt being stored by mistake.
MAX_STORED_TEXT_CHARS = 300


class SparseVector(BaseModel):
    """A sparse vector such as a BM25 term-weight vector: parallel index and value lists."""

    indices: list[int] = Field(default_factory=list)
    values: list[float] = Field(default_factory=list)

    @model_validator(mode="after")
    def _same_length(self) -> Self:
        if len(self.indices) != len(self.values):
            raise ValueError("indices and values must have the same length")
        return self


class VectorRecord(BaseModel):
    """One stored item, keyed by an ID that already exists elsewhere (e.g. articles.url_hash).

    `text` is the headline only (COMPLIANCE.md RET-4). Metadata holds non-personal values such as
    publisher, topic and date, never names or quotes from articles (ING-6)."""

    key: str = Field(min_length=1)
    dense: list[float] = Field(min_length=1)
    sparse: SparseVector | None = None
    text: str = Field(default="", max_length=MAX_STORED_TEXT_CHARS)
    metadata: dict[str, MetadataValue] = Field(default_factory=dict)


class VectorMatch(BaseModel):
    """A search result. Dense-only scores are cosine similarity; hybrid scores are fusion
    scores, and rerankers replace them with their own. Only the order is comparable across
    search modes."""

    key: str
    score: float
    text: str = ""
    metadata: dict[str, MetadataValue] = Field(default_factory=dict)


class VectorStore(Protocol):
    def upsert(self, records: Sequence[VectorRecord]) -> None:
        """Insert or overwrite records by key."""
        ...

    def search(
        self,
        dense: Sequence[float],
        *,
        sparse: SparseVector | None = None,
        limit: int = 10,
        where: Mapping[str, MetadataValue] | None = None,
    ) -> list[VectorMatch]:
        """Best matches first. With `sparse`, dense and sparse results are fused (hybrid).
        `where` keeps only records whose metadata equals every given value."""
        ...

    def get(self, keys: Sequence[str]) -> list[VectorRecord]:
        """Stored records for the keys that exist, in no particular order."""
        ...

    def delete(self, keys: Sequence[str]) -> None:
        """Remove records by key. Unknown keys are ignored."""
        ...

    def count(self) -> int: ...


class DenseEmbedder(Protocol):
    dimensions: int

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class SparseEmbedder(Protocol):
    def embed_documents(self, texts: Sequence[str]) -> list[SparseVector]: ...

    def embed_query(self, text: str) -> SparseVector: ...


class Reranker(Protocol):
    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        """One relevance score per text; higher is more relevant."""
        ...
