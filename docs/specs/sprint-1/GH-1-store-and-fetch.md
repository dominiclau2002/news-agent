# GH-1 — Store and fetch

The GitHub issue is authoritative for the acceptance criteria once it exists; until then they live here and are copied into the issue when it is created.

## Goal

Create the database schema and a command that fetches approved feeds and topic queries into `articles`.

## Depends on

sprint-0 scaffold (config, security helpers).

## Scope

- `migrations/001_init.sql` creating every table in `.claude/rules/database.md` with the listed keys, uniques and foreign keys.
- A tiny migration runner (`python -m newsbot.db.migrate`) that applies unapplied files in order and records them in `schema_migrations`.
- `core/sources.py`: fetch an RSS/Atom feed or a Google News RSS search URL for a topic query, with the configured User-Agent, 15 s timeout and 1 s per-host spacing. Returns plain `Article` objects.
- `core/filter.py` (pure): normalise URLs (strip tracking params), hash them, keep items from the last 26 hours.
- `jobs/fetch.py`: for each approved source and each topic query, fetch, filter and insert new articles (skip existing `url_hash`).
- A seed command that inserts the admins from `ADMIN_TELEGRAM_IDS` as `active` admins.

## Out of scope

Summaries, Telegram, the bot service, schedules.

## Acceptance criteria and verification

- Unit tests for URL normalisation, hashing and the time window, using saved feed fixtures (no network).
- Running the migration twice changes nothing the second time.
- Running the fetch twice against the same fixtures inserts no duplicates.
