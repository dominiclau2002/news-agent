# GH-1 — Store and fetch

The GitHub issue is authoritative for the acceptance criteria once it exists; until then they live here and are copied into the issue when it is created.

## Goal

Create the database schema and a command that fetches approved feeds and topic queries into `articles`.

## Depends on

sprint-0 scaffold (config, security helpers).

## Scope

- `migrations/001_init.sql` creating every table in `.claude/rules/database.md` with the listed keys, uniques and foreign keys.
- A tiny migration runner (`python -m newsbot.db.migrate`) that applies unapplied files in order and records them in `schema_migrations`.
- `core/sources.py`: fetch an approved RSS/Atom feed or a Google News RSS search URL for a topic query, with the configured User-Agent, 15 s timeout, size cap and 1 s per-host spacing (SRC-7). It requests feed URLs only, never an item link (SRC-2, GN-2). A `401`, `403`, `451`, `robots.txt` disallow, login or paywall response stops that feed and counts a refusal; 3 in a row suspend the source (SRC-3). Returns plain `Article` objects with the excerpt cut to the cap at parse time (ING-1, ING-2). Google News items carry the publisher from their `<source>` element (GN-3).
- Only sources whose publisher is approved with recorded terms are fetched (SRC-4).
- `core/filter.py` (pure): normalise URLs (strip tracking params), hash them, keep items from the last 26 hours.
- `jobs/fetch.py`: a function the digest job calls in the same process (ING-4). For each approved source and each topic query, fetch, filter and insert new article **metadata** (skip existing `url_hash`). Excerpts are returned in memory and never written (ING-3).
- A seed command that inserts the admins from `ADMIN_TELEGRAM_IDS` as `active` admins.

## Out of scope

Summaries, Telegram, the bot service, schedules.

## Acceptance criteria and verification

- Unit tests for URL normalisation, hashing and the time window, using synthetic feed fixtures with invented people (no network, RET-5).
- Tests show: a full-text Atom entry is cut to the excerpt cap; no excerpt reaches the database; a `403` or `robots.txt` disallow stops the feed; a source without recorded terms is not fetched; the fetcher never requests an item link.
- Running the migration twice changes nothing the second time.
- Running the fetch twice against the same fixtures inserts no duplicates.
