"""Contract tests every VectorStore implementation must pass, plus HybridSearcher tests.

Add a new implementation (e.g. pgvector) to `STORE_FACTORIES`; every test then runs on it.
"""

import math
import subprocess
import sys
from collections.abc import Callable, Sequence

import pytest
from qdrant_client import QdrantClient

from newsbot.db.vector import (
    MAX_STORED_TEXT_CHARS,
    Document,
    HybridSearcher,
    SparseVector,
    VectorRecord,
    VectorStore,
)
from newsbot.db.vector.qdrant import QdrantVectorStore, open_qdrant_store

VOCAB = ["chip", "election", "football", "rate", "ai", "vote"]
DIMENSIONS = len(VOCAB) + 1


def bag(text: str) -> list[float]:
    """Fake dense embedding: word counts over VOCAB plus a constant so no vector is zero."""
    words = text.lower().split()
    return [float(words.count(word)) for word in VOCAB] + [0.1]


def sparse_bag(text: str) -> SparseVector:
    words = text.lower().split()
    hits = [(i, float(words.count(w))) for i, w in enumerate(VOCAB) if w in words]
    return SparseVector(indices=[i for i, _ in hits], values=[v for _, v in hits])


class FakeDense:
    dimensions = DIMENSIONS

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [bag(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return bag(text)


class FakeSparse:
    def embed_documents(self, texts: Sequence[str]) -> list[SparseVector]:
        return [sparse_bag(t) for t in texts]

    def embed_query(self, text: str) -> SparseVector:
        return sparse_bag(text)


class LengthReranker:
    """Fake reranker: prefers shorter texts, so it visibly reorders results."""

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        return [-float(len(t)) for t in texts]


def qdrant_memory() -> VectorStore:
    return QdrantVectorStore(QdrantClient(":memory:"), "articles", DIMENSIONS)


STORE_FACTORIES: list[Callable[[], VectorStore]] = [qdrant_memory]


@pytest.fixture(params=STORE_FACTORIES, ids=lambda f: f.__name__)
def store(request) -> VectorStore:
    return request.param()


def record(key: str, text: str, **metadata) -> VectorRecord:
    return VectorRecord(
        key=key, dense=bag(text), sparse=sparse_bag(text), text=text, metadata=metadata
    )


# --- contract -------------------------------------------------------------------------


def test_empty_store(store):
    store.upsert([])
    assert store.count() == 0
    assert store.get([]) == []
    assert store.search(bag("chip")) == []
    assert store.get(["missing"]) == []


def test_upsert_overwrites_by_key(store):
    store.upsert([record("a", "chip"), record("b", "vote")])
    store.upsert([record("a", "football", topic_id=3)])
    assert store.count() == 2
    (stored,) = store.get(["a"])
    assert stored.text == "football"
    assert stored.metadata == {"topic_id": 3}


def test_dense_search_orders_by_cosine_similarity(store):
    store.upsert([record("chip", "chip"), record("mixed", "chip ai"), record("vote", "vote")])
    matches = store.search(bag("chip"))
    assert [m.key for m in matches] == ["chip", "mixed", "vote"]
    assert matches[0].score == pytest.approx(1.0, abs=1e-3)
    assert matches[0].score > matches[1].score > matches[2].score


def test_search_respects_limit(store):
    store.upsert([record(str(i), "chip") for i in range(5)])
    assert len(store.search(bag("chip"), limit=2)) == 2


def test_where_filters_on_metadata_equality(store):
    store.upsert(
        [
            record("a", "chip", topic_id=1, lang="en"),
            record("b", "chip", topic_id=2, lang="en"),
            record("c", "chip", topic_id=1, lang="de"),
        ]
    )
    matches = store.search(bag("chip"), where={"topic_id": 1, "lang": "en"})
    assert [m.key for m in matches] == ["a"]
    hybrid = store.search(bag("chip"), sparse=sparse_bag("chip"), where={"topic_id": 2})
    assert [m.key for m in hybrid] == ["b"]


def test_hybrid_search_finds_keyword_match(store):
    # "rate" alone is nearly orthogonal to the dense query, but BM25 matches it exactly.
    store.upsert(
        [record("rate", "rate"), record("ai", "ai ai ai chip"), record("football", "football")]
    )
    query = "rate chip"
    dense_only = [m.key for m in store.search(bag(query), limit=1)]
    hybrid = [m.key for m in store.search(bag(query), sparse=sparse_bag(query), limit=3)]
    assert "rate" in hybrid[:2]
    assert hybrid[-1] == "football"
    assert dense_only  # dense search alone still returns something


def test_get_round_trips_vectors_text_and_metadata(store):
    original = record("a", "chip vote", source_id=7, preferred=True)
    store.upsert([original])
    (stored,) = store.get(["a", "missing"])
    assert stored.key == "a"
    # Stores may normalise dense vectors (Qdrant does for cosine), so compare direction.
    dot = sum(a * b for a, b in zip(stored.dense, original.dense, strict=True))
    norms = math.hypot(*stored.dense) * math.hypot(*original.dense)
    assert dot / norms == pytest.approx(1.0, abs=1e-6)
    assert stored.sparse is not None
    assert sorted(stored.sparse.indices) == sorted(original.sparse.indices)
    assert stored.text == "chip vote"
    assert stored.metadata == {"source_id": 7, "preferred": True}


def test_record_without_sparse_is_found_by_dense_search(store):
    store.upsert([VectorRecord(key="plain", dense=bag("chip"))])
    (stored,) = store.get(["plain"])
    assert stored.sparse is None
    assert [m.key for m in store.search(bag("chip"), sparse=sparse_bag("chip"))] == ["plain"]


def test_delete_removes_and_ignores_unknown_keys(store):
    store.upsert([record("a", "chip"), record("b", "vote")])
    store.delete(["a", "never-stored"])
    store.delete([])
    assert store.count() == 1
    assert [m.key for m in store.search(bag("chip"))] == ["b"]


def test_wrong_dimensions_are_rejected(store):
    with pytest.raises(ValueError):
        store.upsert([VectorRecord(key="bad", dense=[1.0, 0.0])])


# --- models -----------------------------------------------------------------------------


def test_sparse_vector_requires_matching_lengths():
    with pytest.raises(ValueError):
        SparseVector(indices=[1, 2], values=[1.0])


# --- HybridSearcher -------------------------------------------------------------------


# Synthetic articles (COMPLIANCE.md RET-5). `text` stands in for headline plus excerpt.
DOCS = [
    Document(
        key="long",
        text="chip chip ai " + "ai " * 10,
        headline="Invented chipmaker shows a long list of AI parts",
        metadata={"topic_id": 1},
    ),
    Document(key="short", text="chip", headline="Chip", metadata={"topic_id": 1}),
    Document(
        key="other",
        text="football vote",
        headline="Invented club holds a fan vote",
        metadata={"topic_id": 2},
    ),
]


def test_searcher_indexes_and_searches(store):
    searcher = HybridSearcher(store, FakeDense(), FakeSparse())
    searcher.index(DOCS)
    searcher.index([])
    assert store.count() == 3
    matches = searcher.search("football", limit=1)
    assert [m.key for m in matches] == ["other"]
    assert [m.key for m in searcher.search("chip", where={"topic_id": 2})] == ["other"]


def test_searcher_reranks_candidates_and_applies_limit(store):
    searcher = HybridSearcher(store, FakeDense(), FakeSparse(), reranker=LengthReranker())
    searcher.index(DOCS)
    matches = searcher.search("chip ai", limit=2)
    assert len(matches) == 2
    assert matches[0].key == "short"  # the reranker prefers the shortest text
    assert matches[0].score >= matches[1].score


def test_searcher_without_sparse_embedder_uses_dense_only(store):
    searcher = HybridSearcher(store, FakeDense())
    searcher.index(DOCS)
    assert store.get(["short"])[0].sparse is None
    assert searcher.search("vote", limit=1)[0].key == "other"


def test_searcher_stores_headline_not_embedded_text(store):
    """COMPLIANCE.md ING-3, RET-4: the embedded text (with the excerpt) is never stored."""
    searcher = HybridSearcher(store, FakeDense(), FakeSparse())
    searcher.index(DOCS)
    stored = {r.key: r.text for r in store.get([d.key for d in DOCS])}
    assert stored == {d.key: d.headline for d in DOCS}
    assert all(m.text != DOCS[0].text for m in searcher.search("chip ai"))


def test_stored_text_is_capped_to_headline_length():
    """COMPLIANCE.md RET-4: an excerpt-sized text cannot reach the store."""
    too_long = "x" * (MAX_STORED_TEXT_CHARS + 1)
    with pytest.raises(ValueError):
        VectorRecord(key="a", dense=[1.0], text=too_long)
    with pytest.raises(ValueError):
        Document(key="a", text="chip", headline=too_long)


def test_searcher_with_reranker_on_empty_store_returns_nothing(store):
    searcher = HybridSearcher(store, FakeDense(), FakeSparse(), reranker=LengthReranker())
    assert searcher.search("vote") == []


# --- Qdrant specifics -----------------------------------------------------------------


def test_open_qdrant_store_persists_to_a_folder(tmp_path):
    first = open_qdrant_store(tmp_path / "q", "articles", DIMENSIONS)
    first.upsert([record("a", "chip")])
    first.client.close()
    reopened = open_qdrant_store(tmp_path / "q", "articles", DIMENSIONS)
    assert reopened.count() == 1
    reopened.client.close()


def test_importing_the_interface_loads_no_vector_libraries():
    code = (
        "import sys, newsbot.db.vector; "
        "assert 'qdrant_client' not in sys.modules; assert 'fastembed' not in sys.modules"
    )
    # Fixed interpreter and arguments, no shell: a fresh process so other tests' imports
    # don't hide a regression.
    subprocess.run([sys.executable, "-c", code], check=True)  # noqa: S603
