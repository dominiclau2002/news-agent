# GH-7 — More LLM providers for the preference parser

The GitHub issue is authoritative for the acceptance criteria once it exists; until then they live here and are copied into the issue when it is created.

## Goal

Add OpenAI, Gemini and OpenAI-compatible adapters for `PreferenceParser`.

## Depends on

GH-2.

## Scope

- `core/preferences/openai.py` and `core/preferences/gemini.py` with each vendor's official SDK, the same prompt and schema, selected by `LLM_PROVIDER`.
- OpenAI-compatible providers (for example DeepSeek, or a local model behind Ollama or vLLM) reuse the `openai` adapter with an `LLM_BASE_URL` setting.
- Each provider is enabled only after the owner records its terms check in `COMPLIANCE.md` §13 (AI-4).

## Out of scope

Anything not listed.

## Acceptance criteria and verification

- Contract tests shared by every adapter with recorded fake responses.
- One live run per provider recorded in the issue or PR.
