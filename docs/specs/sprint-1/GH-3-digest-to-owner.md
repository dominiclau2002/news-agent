# GH-3 — Digest to owner

The GitHub issue is authoritative for the acceptance criteria once it exists; until then they live here and are copied into the issue when it is created.

## Goal

Send a working daily digest to the admins only, from a scheduled GitHub Actions run.

## Depends on

GH-1, GH-2.

## Scope

- `core/format.py` (pure): build Telegram HTML from validated `TopicDigest` objects, escape every field, split under 4,096 characters, fall back to a headline list for topics with no digest. Every item shows the publisher name and link ("via Google News" for those items), and every digest carries the AI-generated label (DEL-1, DEL-2, GN-5).
- `core/telegram.py`: `sendMessage` with `retry_after` handling; never logs the token or the request URL.
- `jobs/digest.py`: fetch, summarise, then send to each active admin; record `deliveries` so a re-run sends nothing new. Excerpts stay in memory and are dropped at the end of the run (ING-3). A purge step then deletes data past 30 days and the matching vector records (RET-1).
- On any unhandled error, send the admins a short "digest failed" message without secrets or stack traces.
- `.github/workflows/digest.yml`: enable the once-a-day schedule at a fixed UTC time (the owner picks the hour).

## Out of scope

Bot commands, other users.

## Acceptance criteria and verification

- Unit tests for escaping, splitting and the fallback.
- A manual `workflow_dispatch` run delivers one digest; a second run the same day sends nothing.
