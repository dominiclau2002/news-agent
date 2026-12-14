# GH-3 — Ranked digest to the owner

The GitHub issue is authoritative for the acceptance criteria once it exists; until then they live here and are copied into the issue when it is created.

## Goal

Once a day, and on `/now`, select the items that fit the owner's profile and send them verbatim with links.

## Depends on

GH-1, GH-2, GH-8.

## Scope

- Indexing: embed headline + excerpt of new items with the local dense and BM25 models; upsert vectors keyed by `url_hash` (AI-6).
- Retrieval: hybrid search with the profile's `query` (plus include keywords and positive topics) over items inside `freshness_hours` that have no `deliveries` row.
- Filter (`core/filter.py`, pure, FLT-1 to FLT-3): drop muted sources and authors, items matching `exclude_keywords` or negative-weight topics, and items matching the default blocklist when `blocklist_enabled`. Count drops per reason.
- Rank (`core/rank.py`): cross-encoder score of the profile query against headline + excerpt read from Postgres; then small, documented boosts for preferred sources, preferred authors and include keywords, and a vote adjustment from GH-6. Drop near-duplicates (vector similarity above a set threshold, keep the higher score). Keep the top `max_items`.
- `core/format.py` (pure, ART-4, ART-5): each item as in `.claude/rules/telegram-bot.md`, every field escaped, split under 4,096 characters, thumbs buttons per item.
- `core/telegram.py`: `sendMessage` with `retry_after` handling; never logs the token or the request URL.
- `jobs/digest.py`: fetch (GH-1), index, rank, send, record `deliveries`, then purge items, deliveries and vectors past retention (RET-1) and write `job_runs` counts. No LLM call anywhere in this path (AI-2).
- `.github/workflows/digest.yml`: the once-a-day schedule at a fixed UTC time (the owner picks the hour).
- `/now`: runs the same path on demand. Where it runs depends on the hosting choice (the embedded Qdrant folder lives with the job); record the decision in this spec before building it.
- On an unhandled error, send the owner a short "digest failed" message without secrets or stack traces.

## Out of scope

Vote storage (GH-6), other LLM providers (GH-7).

## Acceptance criteria and verification

- Unit tests with fake embedders and reranker: muted sources and authors never appear; excluded keywords drop items; the blocklist applies only when enabled; an item is never sent twice; output fields equal the stored fields character for character (ART-2); every field is escaped; no LLM client is constructed in the digest path.
- Purge test: items, deliveries and vectors past retention are deleted.
- A manual `workflow_dispatch` run delivers one digest; a second run the same day sends nothing new.
