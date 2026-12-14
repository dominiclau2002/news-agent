# GH-2 — Preference profile and LLM parser

The GitHub issue is authoritative for the acceptance criteria once it exists; until then they live here and are copied into the issue when it is created.

## Goal

Turn the owner's free text into a validated `PreferenceProfile` (JSONB), confirmed by the owner before it is saved.

## Depends on

GH-1 (tables), GH-4 (bot service).

## Scope

- `core/preferences/schema.py`: the `PreferenceProfile` Pydantic model from `.claude/rules/llm.md`, with `extra="forbid"` and every limit enforced.
- `core/preferences/base.py`: the `PreferenceParser` protocol. `core/preferences/claude.py`: implementation with the official `anthropic` SDK and structured output via `messages.parse()`, default model `claude-opus-5-5`. Check `stop_reason` and treat a refusal as a failure.
- Prompt `core/preferences/prompts/preference_parser_v1.md`: the owner's text goes in a tagged block marked as data; the model returns the whole new profile. Input is the free text, the current profile and the lists of source IDs with names and of topics. No feed content, no Telegram IDs (AI-1, AI-2).
- Validation (pure, AI-3): schema limits, source IDs that exist, no markup in strings. A plain-text diff between the old and new profile.
- Bot flow: any non-command text from the owner goes to the parser; the reply shows the diff with Confirm and Cancel buttons; Confirm saves a new `preferences` version (keep the last 20) with the free text, prompt version and model. Button edits (`/topics`, `/sources`) change the profile in code without the LLM.
- `/profile` shows the current profile in plain text.
- A `FakePreferenceParser` for tests.

## Out of scope

Ranking with the profile (GH-3). Other LLM providers (GH-7).

## Acceptance criteria and verification

- Unit tests with `FakePreferenceParser`: valid output produces a diff and saves only after Confirm; Cancel changes nothing; unknown fields, unknown source IDs, over-limit lists and markup are rejected; a parser failure leaves the profile unchanged and tells the owner.
- A test shows the request to the parser contains no feed content and no Telegram IDs.
- One live run with a real key, recorded in the issue or PR with token usage (manual).
