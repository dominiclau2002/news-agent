# GH-8 — Vector store interface with a Qdrant hybrid-search implementation

The GitHub issue is authoritative for the acceptance criteria once it exists; until then they live here and are copied into the issue when it is created.

**Issue status:** the repository is not on GitHub yet, so issue GH-8 does not exist. The owner approved building this against this draft spec on 2026-12-13 and will open the issue, with these criteria, once the repository exists.

## Goal

Give the project a swappable vector store so the owner can get hands-on with a dedicated vector database locally, while keeping the code ready for a pgvector implementation in production.

## Decisions (owner, 2026-12-13)

- **Qdrant, not ChromaDB.** `chromadb` 1.5.9 failed pip-audit (four advisories in its server and auth code, four in its `orjson` dependency, no fixed releases), so it was removed. The owner chose Qdrant instead.
- **Pinned versions** in the `vector` dependency group: `qdrant-client[fastembed]==1.20.1` and `fastembed==0.9.1`. pip-audit is clean with them. The bot service image does not install this group.
- **Embedded local mode only.** `QdrantClient(path=...)` or `QdrantClient(":memory:")`; no Qdrant server.
- **Hybrid search with reranking.** Dense vectors and BM25 sparse vectors (IDF applied by Qdrant), fused with reciprocal rank fusion, then optionally reranked by a cross-encoder.
- **Local models only.** FastEmbed runs the models on the machine (dense `BAAI/bge-small-en-v1.5`, sparse `Qdrant/bm25`, reranker `Xenova/ms-marco-MiniLM-L-6-v2`); they download once from Hugging Face on first use. No paid embedding API, so the cost rule is unaffected.
- **Pinned models.** Each model is downloaded with `huggingface_hub` at a fixed commit, only the files FastEmbed needs, and every ONNX weight file is checked against its SHA-256 before FastEmbed loads it from that folder (`specific_model_path`). A mismatch raises `ModelIntegrityError`. The repositories contain no pickle or code files; ONNX weights are data that `onnxruntime` interprets. `huggingface-hub==1.33.0` is declared in the `vector` group because the code imports it directly.
- Postgres stays the system of record. Vector records are keyed by existing IDs (e.g. `articles.url_hash`) so a store can be rebuilt from Postgres.
- Stores never compute embeddings; embedders do, and the caller passes vectors in. This keeps stores interchangeable (pgvector has no embedding function) and keeps tests off the network.

## Depends on

sprint-0 scaffold. Independent of GH-1 to GH-7; using it in the digest job (for example semantic dedupe or topic matching) is a later issue.

## Scope

- `src/newsbot/db/vector/base.py`: Pydantic `SparseVector`, `VectorRecord`, `VectorMatch`; protocols `VectorStore`, `DenseEmbedder`, `SparseEmbedder`, `Reranker`. No library imports.
  - `upsert(records)`, `search(dense, sparse=None, limit, where)`, `get(keys)`, `delete(keys)`, `count()`.
  - Dense-only scores are cosine similarity; hybrid scores are fusion scores (order only).
  - `where` is equality on metadata keys only, so every backend can support it.
- `src/newsbot/db/vector/search.py`: `HybridSearcher` that embeds and indexes documents, runs a hybrid search and optionally reranks the candidates. Depends only on the protocols.
- `src/newsbot/db/vector/qdrant.py`: `QdrantVectorStore` (named `dense` cosine vector, `bm25` sparse vector with the IDF modifier, UUIDv5 point IDs from the record key) and `open_qdrant_store(path, collection, dimensions)`.
- `src/newsbot/db/vector/fastembed_models.py`: FastEmbed adapters for the three protocols, loading models lazily.
- Settings: `QDRANT_PATH` (default `.qdrant`, gitignored).
- Compliance (added 2026-12-14): `Document.text` is embedded in memory only; the store keeps `Document.headline`, and `VectorRecord.text` is capped at `MAX_STORED_TEXT_CHARS` so an excerpt cannot be stored (ING-3, RET-4).

## Out of scope

The pgvector implementation, using the store in the digest job, a Qdrant server or Qdrant Cloud.

## Acceptance criteria and verification

- Contract tests in `tests/test_vector_store.py` run against every implementation in one parameter list (today the in-memory Qdrant store; pgvector joins later). They cover upsert and overwrite, dense ordering and scores, hybrid search finding a keyword-only match, `limit`, `where`, `get`, `delete` and `count`.
- `HybridSearcher` tests with fake embedders and a fake reranker show that reranking reorders results and respects `limit`.
- Tests use fakes and the in-memory client: no network, no model download. A test shows the real pins reject files that do not match their hashes.
- Live check (manual, 2026-12-13): the three pinned models downloaded, both weight files matched their hashes, and the README example ranked the expected articles first in dense, hybrid and reranked modes.
- Importing `newsbot.db.vector` does not import `qdrant_client` or `fastembed`.
- pip-audit is clean with the `vector` group included; the Docker image does not contain the `vector` group.
