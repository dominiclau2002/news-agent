# GH-6 — Thumbs feedback

The GitHub issue is authoritative for the acceptance criteria once it exists; until then they live here and are copied into the issue when it is created.

## Goal

Let the owner vote on items and use the votes in ranking, with no LLM.

## Depends on

GH-3, GH-4.

## Scope

- Thumbs-up and thumbs-down buttons under each item (`f:u:<item_id>`, `f:d:<item_id>`). One vote per item; a new vote replaces the old one. Answer with `answerCallbackQuery`.
- Ranking adjustment in `core/rank.py`: compare each candidate's vector with the vectors of liked and disliked items from the last 180 days, and add a small, bounded adjustment. Liked and disliked sources get a small boost or penalty too. The weights are constants in code and documented.
- Votes never call the LLM (AI-2). Free-text changes go through GH-2.

## Out of scope

Anything not listed.

## Acceptance criteria and verification

- Tests with fixtures: a vote is stored and replaced; liked-like items move up and disliked-like items move down within the bound; no LLM client is used.
