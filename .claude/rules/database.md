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
- `COMPLIANCE.md` §5, §8 and §10 are binding here: excerpts capped at 500
  characters, no full text, no usernames, no people index, 30-day item
  retention.

## Data model

| Table | Key columns | Written by |
| :---- | :---- | :---- |
| `owner` | `telegram_user_id` PK, `chat_id`, `privacy_notice_sent_at`, `created_at`. One row only (SCOPE-1) | bot |
| `sources` | `id`, `feed_url` unique, `name`, `publisher`, `terms_url`, `terms_summary`, `terms_checked_at`, `status` (approved/suspended/removed), `refusal_count`, `added_at` | bot, digest job |
| `topics` | `id`, `name` unique | bot |
| `items` | `id`, `url_hash` unique, `url`, `headline`, `excerpt` (<= 500 chars, ART-3), `author`, `source_id`, `published_at`, `fetched_at` | digest job |
| `preferences` | `id`, `profile` (JSONB, `PreferenceProfile`), `free_text` (the text that produced it, or null for button edits), `prompt_version`, `model`, `created_at`, `is_current`. Last 20 versions kept (OWN-1) | bot |
| `feedback` | `item_id`, `vote` (+1/-1), `created_at`. One vote per item; a new vote replaces the old one | bot |
| `deliveries` | `item_id`, `delivered_at`, `run_id`, `message_id` | digest job |
| `job_runs` | `id`, `started_at`, `finished_at`, `stage_counts` (JSONB of counts only) | digest job |

## Invariants

1. The owner is keyed by `telegram_user_id`; usernames are never stored.
2. Exactly one `preferences` row has `is_current = true`. Saving a new
   version and moving the flag happen in one transaction; versions beyond
   the last 20 are deleted in the same transaction.
3. `preferences.profile` is written only after it passes `PreferenceProfile`
   validation and the owner confirms it (AI-3).
4. `items.url_hash` is the hash of the normalised URL (tracking parameters
   stripped), so the same item from a re-run is not stored twice.
5. An item is sent at most once: the digest skips items with a
   `deliveries` row.
6. No column stores full article text or people extracted from articles
   (ART-3, ART-6).
7. A source cannot be `approved` without `terms_url` and
   `terms_checked_at` (SRC-4).
8. The purge step deletes `items` and `deliveries` older than 30 days,
   `feedback` older than 180 days, and the matching vector records
   (RET-1). Feedback rows whose item is purged keep only the vote and the
   item's vector-derived signal, so `feedback.item_id` is a soft reference.
9. `/forgetme` deletes the `owner` row, every `preferences` version and all
   `feedback` (OWN-3).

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
- Records are keyed by an existing ID (`items.url_hash`), so the vector
  store can be rebuilt from Postgres at any time. Postgres stays the
  system of record.
- Every implementation passes the shared contract tests in
  `tests/test_vector_store.py`. Dense-only scores are cosine similarity
  (1.0 means the same direction); hybrid scores are fusion scores and only
  their order is meaningful.
- Vectors are computed from headline + excerpt (`Document.text`). The
  store keeps the headline as its stored text, capped at
  `MAX_STORED_TEXT_CHARS`; Postgres (`items`) is the system of record for
  the excerpt, and the reranker reads headline + excerpt from there by key.
- Vector records are deleted together with their `items` row by the purge
  step (RET-1).
- Embeddings come from embedders and are passed in; stores never embed text
  themselves. Models run locally (FastEmbed), never a paid embedding API.
  Every model is pinned to a Hugging Face commit with SHA-256 hashes for its
  weight files (`fastembed_models.py`); never let FastEmbed fetch "latest".
  Changing a pin means reviewing the new files and updating the hashes.
  Tests use fake embedders and never download a model.
