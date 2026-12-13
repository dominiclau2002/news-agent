# GH-6 — Daily delivery to every user, and `/now`

The GitHub issue is authoritative for the acceptance criteria once it exists; until then they live here and are copied into the issue when it is created.

## Goal

Send every active user their personalised digest in the one daily run, and let them ask for it on demand.

There are no per-user delivery hours or time zones (owner decision, 2026-12-13): the digest goes out once a day at the fixed UTC time set in `digest.yml`.

## Depends on

GH-3, GH-4.

## Scope

- The daily job sends to every active user (not only admins) who has no `deliveries` row for today's digest date.
- `/now` sends today's digest immediately and counts as the day's delivery, so the scheduled run skips that user. If today's topic digests are not built yet, it says so instead of triggering a summary.

## Out of scope

Feedback, more providers, per-user hours.

## Acceptance criteria and verification

- Unit tests: a user with a delivery today is skipped; `/now` records the delivery; a pending or blocked user gets nothing.
- Live: a second user receives the digest in the daily run, and `/now` works before it.
