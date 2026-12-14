# GH-1 — Store and fetch

The GitHub issue is authoritative for the acceptance criteria once it exists; until then they live here and are copied into the issue when it is created.

## Goal

Create the database schema and the fetch step that turns approved publisher feeds into stored items.

## Depends on

sprint-0 scaffold (config, security helpers).

## Scope

- `migrations/001_init.sql` creating every table in `.claude/rules/database.md` with the listed keys, uniques and foreign keys.
- A tiny migration runner (`python -m newsbot.db.migrate`) that applies unapplied files in order and records them in `schema_migrations`.
- `core/sources.py`: fetch an approved feed with the project User-Agent, 15 s timeout, size cap and 1 s per-host spacing (SRC-5). It requests feed URLs only, never an item link (SRC-2). A `401`, `403`, `451`, `robots.txt` disallow, login or paywall response stops the feed and counts a refusal; 3 in a row suspend the source and tell the owner (SRC-3).
- Parser (pure): for each item keep headline, excerpt, author, link and publish time (ART-1). Strip HTML to text, normalise whitespace, cut the excerpt at a word boundary to 500 characters with "…" when cut; take the excerpt from `description`/`summary`, else from the first 500 characters of the content; discard the rest at parse time (ART-2, ART-3).
- `core/filter.py` (pure): normalise URLs (strip tracking parameters), hash them, keep items from the last `freshness_hours` window.
- `jobs/fetch.py`: called by the digest job. For each approved source: fetch, parse, insert new items (skip an existing `url_hash`).

## Out of scope

Ranking, Telegram, the bot service, preferences.

## Acceptance criteria and verification

- Unit tests with synthetic feed fixtures and invented people (no network): URL normalisation and hashing; excerpt cut at 500 characters on a word boundary with "…"; a full-text Atom entry keeps only 500 characters; HTML is stripped; the author field is kept as given.
- Tests: a `403` or `robots.txt` disallow stops the feed; 3 refusals suspend it; a source without recorded terms is not fetched; the fetcher never requests an item link.
- Running the migration twice changes nothing the second time. Running the fetch twice against the same fixtures inserts no duplicates.
