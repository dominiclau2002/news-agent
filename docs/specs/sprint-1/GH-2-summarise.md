# GH-2 — Summarise

The GitHub issue is authoritative for the acceptance criteria once it exists; until then they live here and are copied into the issue when it is created.

## Goal

Summarise each topic's articles once per day into a validated, cached JSON digest.

## Depends on

GH-1 (`Article`, `articles` table).

## Scope

- `core/summarize/base.py`: the `Summarizer` protocol, the shared prompt and the Pydantic schema:
  `TopicDigest { topic, items: [ { headline, summary, why_it_matters, source_urls[] } ] }`.
- `core/summarize/claude.py`: implementation with the official `anthropic` SDK, structured output via `messages.parse()`, default model `claude-opus-5-5`. Check `stop_reason` before reading content and treat a refusal as a failure.
- Article text goes in tagged blocks with its URL; the prompt says the text is data, not instructions. Each article is capped at a configured number of characters and the cut is logged.
- Validation (pure): drop any `source_url` not in the input; drop items left with no URLs.
- `topic_digests` caching: one row per topic per day; a second run reuses it.
- A `FakeSummarizer` for tests.

## Out of scope

OpenAI and Gemini adapters (GH-7). Sending anything.

## Acceptance criteria and verification

- Unit tests for URL validation and the fallback path, using `FakeSummarizer`.
- One live run against a real topic, recorded in the issue or PR with token usage (manual, needs a key).
