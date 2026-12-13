---
paths:
  - "migrations/**"
  - "src/newsbot/db/**"
---

- Schema changes go through committed SQL files in `migrations/`, applied
  in name order (`001_init.sql`, `002_...sql`) and recorded in
  `schema_migrations`. Never edit an applied migration; add a new one.
- The database provider is not chosen yet. Ask before writing
  provider-specific SQL or adding a driver.
- Queries are parameterised. Never build SQL with string formatting.
- Never log SQL parameters.

## Data model

| Table | Key columns | Written by |
| :---- | :---- | :---- |
| `users` | `telegram_user_id` PK, `chat_id`, `username`, `role` (admin/user), `status` (pending/active/blocked), `created_at` | bot |
| `topics` | `id`, `name` unique, `query`, `created_by` | bot |
| `user_topics` | `user_id`, `topic_id`, `include_kw[]`, `exclude_kw[]` | bot |
| `sources` | `id`, `feed_url` unique, `name`, `status` (pending/approved/rejected), `proposed_by`, `reviewed_by`, `reviewed_at` | bot |
| `user_sources` | `user_id`, `source_id`, `mode` (prefer/mute) | bot |
| `articles` | `id`, `url_hash` unique, `url`, `title`, `source_id`, `published_at`, `fetched_at`, `excerpt` | digest job |
| `topic_digests` | `topic_id`, `digest_date`, `payload` (JSON), `model`, `prompt_version` | digest job |
| `deliveries` | `user_id`, `digest_date`, `status`, `message_ids[]` | digest job |
| `feedback` | `user_id`, `article_id`, `vote` | bot |

## Invariants

1. Users are keyed by `telegram_user_id`; `username` is never a key.
2. Each topic has at most one `topic_digests` row per `digest_date`.
3. Each user has at most one `deliveries` row per `digest_date`; the job
   checks it before sending.
4. `articles.url_hash` is the hash of the normalised URL (tracking
   parameters stripped), so the same story from a re-run is not stored
   twice.
5. Shared moderation (`sources.status`) and personal preference
   (`user_sources`) stay in separate tables.
6. There is one digest send a day for everyone; users have no delivery hour
   or time zone.

## Vector store

- Code depends on the protocols in `src/newsbot/db/vector/base.py`
  (`VectorStore`, `DenseEmbedder`, `SparseEmbedder`, `Reranker`), never on
  a client library directly.
- `qdrant.py` is the first implementation: Qdrant in embedded local mode
  (no Qdrant server), `qdrant-client` pinned to an exact version. Do not run
  or connect to a Qdrant server without the owner's approval.
  `pgvector.py` is the planned production implementation; it lives in the
  same Postgres database and arrives through a SQL migration like any other
  schema change.
- Search is hybrid: dense vectors plus BM25 sparse vectors, fused with
  reciprocal rank fusion, then optionally reranked by a cross-encoder in
  `search.py`. Reranking stays outside the store so every store gets it.
- Records are keyed by an existing ID (e.g. `articles.url_hash`), so the
  vector store can be rebuilt from Postgres at any time. Postgres stays the
  system of record.
- Every implementation passes the shared contract tests in
  `tests/test_vector_store.py`. Dense-only scores are cosine similarity
  (1.0 means the same direction); hybrid scores are fusion scores and only
  their order is meaningful.
- Embeddings come from embedders and are passed in; stores never embed text
  themselves. Models run locally (FastEmbed), never a paid embedding API.
  Every model is pinned to a Hugging Face commit with SHA-256 hashes for its
  weight files (`fastembed_models.py`); never let FastEmbed fetch "latest".
  Changing a pin means reviewing the new files and updating the hashes.
  Tests use fake embedders and never download a model.
