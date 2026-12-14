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
- `COMPLIANCE.md` §4, §8 and §10 are binding here: no excerpt or full-text
  columns, no usernames, no people index, 30-day retention.

## Data model

| Table | Key columns | Written by |
| :---- | :---- | :---- |
| `users` | `telegram_user_id` PK, `chat_id`, `role` (admin/user), `status` (pending/active/blocked), `created_at`. No username or display name (USR-2) | bot |
| `topics` | `id`, `name` unique, `query` (keywords matched against items from approved feeds, never sent to a search service, AGG-3), `created_by` | bot |
| `user_topics` | `user_id`, `topic_id`, `include_kw[]`, `exclude_kw[]` | bot |
| `publishers` | `id`, `name`, `domain` unique, `terms_url`, `terms_summary`, `terms_checked_at`, `allow_summary`, `allow_web`, `status` (pending/approved/rejected) | bot |
| `sources` | `id`, `feed_url` unique, `publisher_id` (not null), `status` (pending/approved/rejected/suspended), `refusal_count`, `proposed_by`, `reviewed_by`, `reviewed_at` | bot, digest job |
| `user_sources` | `user_id`, `source_id`, `mode` (prefer/mute) | bot |
| `articles` | `id`, `url_hash` unique, `url`, `title`, `source_id`, `publisher_id`, `topic_id`, `category`, `published_at`, `fetched_at`. No excerpt or full text (ING-3) | digest job |
| `topic_digests` | `topic_id`, `digest_date`, `payload` (JSON; each item carries a `hidden` flag set by a report, TRN-3), `model`, `prompt_version` | digest job, bot |
| `deliveries` | `user_id`, `digest_date`, `status`, `message_ids[]` | digest job |
| `feedback` | `user_id`, `article_id`, `vote`, `created_at` | bot |
| `reports` | `id`, `user_id`, `topic_id`, `digest_date`, `item_url_hash`, `reason` (inaccurate/about_real_person/unsafe/other), `status` (open/restored/removed/corrected), `created_at`, `resolved_at`, `resolved_by`. No free text (TRN-2) | bot |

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
7. No table stores article excerpts, full text, quotes or people extracted
   from articles (ING-3, ING-6).
8. A source cannot be `approved` unless its publisher is `approved` with
   recorded terms (SRC-4). Enforce it with a check in the service and a
   constraint where the database allows.
9. The purge step deletes `articles`, `topic_digests`, `deliveries` and
   `feedback` rows older than 30 days, resolved `reports` 30 days after
   resolution, and the matching vector records (RET-1).
10. `/forgetme` deletes the user and every row keyed to them (TRN-5).
11. Recording a report and hiding its item happen in one transaction
    (TRN-3). The web app never shows an item with an open report.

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
- Records are keyed by an existing ID (e.g. `articles.url_hash`), so
  Postgres stays the system of record. Because excerpts are not stored, a
  rebuilt store embeds headlines only; full embeddings come back on the
  next digest run.
- Every implementation passes the shared contract tests in
  `tests/test_vector_store.py`. Dense-only scores are cosine similarity
  (1.0 means the same direction); hybrid scores are fusion scores and only
  their order is meaningful.
- The store holds embeddings, the key, non-personal metadata and the
  headline as stored text. Never an excerpt (RET-4). `VectorRecord.text`
  is capped in code at `MAX_STORED_TEXT_CHARS`. Excerpts may be embedded
  in memory, through `Document.text`, but are never stored.
- Vector records are deleted together with their `articles` row by the
  purge step (RET-1).
- Embeddings come from embedders and are passed in; stores never embed text
  themselves. Models run locally (FastEmbed), never a paid embedding API.
  Every model is pinned to a Hugging Face commit with SHA-256 hashes for its
  weight files (`fastembed_models.py`); never let FastEmbed fetch "latest".
  Changing a pin means reviewing the new files and updating the hashes.
  Tests use fake embedders and never download a model.
