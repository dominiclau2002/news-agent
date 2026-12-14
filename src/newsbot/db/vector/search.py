"""Hybrid search over any VectorStore: dense + BM25 retrieval, then optional reranking.

Depends only on the protocols in `base.py`, so it works unchanged with pgvector later.
"""

from collections.abc import Mapping, Sequence

from pydantic import BaseModel, Field

from newsbot.db.vector.base import (
    MAX_STORED_TEXT_CHARS,
    DenseEmbedder,
    MetadataValue,
    Reranker,
    SparseEmbedder,
    VectorMatch,
    VectorRecord,
    VectorStore,
)


class Document(BaseModel):
    """An item to index.

    `text` (for example headline plus capped excerpt) is embedded in memory and never stored.
    `headline` is the only text the store keeps, and the reranker scores it (COMPLIANCE.md ING-3,
    RET-4)."""

    key: str = Field(min_length=1)
    text: str
    headline: str = Field(max_length=MAX_STORED_TEXT_CHARS)
    metadata: dict[str, MetadataValue] = Field(default_factory=dict)


class HybridSearcher:
    def __init__(
        self,
        store: VectorStore,
        dense: DenseEmbedder,
        sparse: SparseEmbedder | None = None,
        reranker: Reranker | None = None,
        candidates: int = 50,
    ) -> None:
        self.store = store
        self.dense = dense
        self.sparse = sparse
        self.reranker = reranker
        self.candidates = candidates

    def index(self, documents: Sequence[Document]) -> None:
        """Embed `text`, store the vectors with `headline`, overwrite any with the same key."""
        if not documents:
            return
        texts = [doc.text for doc in documents]
        dense_vectors = self.dense.embed_documents(texts)
        sparse_vectors = (
            self.sparse.embed_documents(texts) if self.sparse else [None] * len(documents)
        )
        self.store.upsert(
            [
                VectorRecord(
                    key=doc.key, dense=d, sparse=s, text=doc.headline, metadata=doc.metadata
                )
                for doc, d, s in zip(documents, dense_vectors, sparse_vectors, strict=True)
            ]
        )

    def search(
        self,
        query: str,
        *,
        limit: int = 10,
        where: Mapping[str, MetadataValue] | None = None,
    ) -> list[VectorMatch]:
        """Hybrid retrieval (dense, plus BM25 when a sparse embedder is set). With a reranker,
        fetch more candidates, rescore them with the reranker and return the best `limit`."""
        fetch = max(limit, self.candidates) if self.reranker else limit
        matches = self.store.search(
            self.dense.embed_query(query),
            sparse=self.sparse.embed_query(query) if self.sparse else None,
            limit=fetch,
            where=where,
        )
        if not self.reranker or not matches:
            return matches[:limit]
        scores = self.reranker.score(query, [match.text for match in matches])
        reranked = [
            match.model_copy(update={"score": score})
            for match, score in zip(matches, scores, strict=True)
        ]
        reranked.sort(key=lambda match: match.score, reverse=True)
        return reranked[:limit]
