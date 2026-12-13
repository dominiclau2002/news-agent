# GH-7 — Feedback and providers

The GitHub issue is authoritative for the acceptance criteria once it exists; until then they live here and are copied into the issue when it is created.

## Goal

Collect 👍/👎 per article and add OpenAI and Gemini summarisers.

## Depends on

GH-2, GH-4.

## Scope

- Feedback buttons under each digest item, stored in `feedback`.
- Optional ranking: within a topic, order items using the user's past votes per source.
- `core/summarize/openai.py` and `core/summarize/gemini.py` with each vendor's official SDK, the same prompt and schema, selected by `LLM_PROVIDER`.
- OpenAI-compatible providers (for example DeepSeek, or a local open-source model behind Ollama or vLLM) reuse the `openai` adapter with an `LLM_BASE_URL` setting.

## Out of scope

Anything not listed.

## Acceptance criteria and verification

- Tests for vote storage and ranking with fixtures.
- One live run per provider recorded in the issue or PR.
