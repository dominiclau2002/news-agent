"""Vector store interface. Importing this package never loads qdrant_client or fastembed;
import `newsbot.db.vector.qdrant` or `newsbot.db.vector.fastembed_models` for those."""

from newsbot.db.vector.base import (
    DenseEmbedder,
    MetadataValue,
    Reranker,
    SparseEmbedder,
    SparseVector,
    VectorMatch,
    VectorRecord,
    VectorStore,
)
from newsbot.db.vector.search import Document, HybridSearcher

__all__ = [
    "DenseEmbedder",
    "Document",
    "HybridSearcher",
    "MetadataValue",
    "Reranker",
    "SparseEmbedder",
    "SparseVector",
    "VectorMatch",
    "VectorRecord",
    "VectorStore",
]
