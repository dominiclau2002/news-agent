# GH-5 — Source moderation

The GitHub issue is authoritative for the acceptance criteria once it exists; until then they live here and are copied into the issue when it is created.

## Goal

Let users suggest feeds, admins approve them, and each user mute or prefer approved sources.

## Depends on

GH-1, GH-4.

## Scope

- `/suggest <feed url>`: accept only `https` URLs, refuse private and local addresses (SSRF guard), check `robots.txt`, fetch once to confirm it parses as a feed, store as `pending`, notify admins with Approve/Reject buttons.
- Approval requires a publisher record with terms URL, terms summary, date checked and the `allow_summary`, `allow_web` and `allow_intermediate` flags (SRC-4). Publisher domains found through Google News are listed to admins as possible publishers (GN-3).
- `/pending` (admins): list pending users and sources.
- `/sources`: approved sources with Mute/Prefer buttons per user (`user_sources`).
- Digest assembly drops muted sources' links for that user and lists preferred sources first.

## Out of scope

Ranking by feedback.

## Acceptance criteria and verification

- Tests: non-https, private-IP and non-feed URLs are refused; a source without recorded terms cannot be approved; a non-admin cannot approve; a mute affects only that user.
