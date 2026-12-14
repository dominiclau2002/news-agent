# GH-5 — Sources

The GitHub issue is authoritative for the acceptance criteria once it exists; until then they live here and are copied into the issue when it is created.

## Goal

Let the owner add, list and remove publisher feeds, with each feed's terms recorded.

## Depends on

GH-1, GH-4.

## Scope

- `/addfeed <url>`: accept only `https` URLs; refuse private and local addresses (SSRF guard, re-checked after redirects); refuse aggregator hosts such as `news.google.com` (AGG-1); check `robots.txt`; fetch once to confirm it parses as a feed.
- The bot then asks for the terms URL and a one-line terms summary, and records the date checked (SRC-4). The source becomes `approved` only when both are given.
- `/sources`: list with status, prefer and mute buttons (GH-4), and a remove button.
- Suspended sources (SRC-3) are listed with the reason count, with a button to retry.

## Out of scope

Ranking by feedback.

## Acceptance criteria and verification

- Tests: non-https, private-IP, aggregator and non-feed URLs are refused; a source without terms is not approved or fetched; remove stops fetching.
