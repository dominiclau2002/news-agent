---
paths:
  - "src/newsbot/core/preferences/**"
---

The LLM has one job: turn the owner's free text into a preference profile
(`COMPLIANCE.md` §6). Cite rule IDs in code and tests.

- Everything provider-specific lives behind the `PreferenceParser`
  protocol in `core/preferences/base.py`. Adapters: `claude.py` (default),
  and later `openai.py`, `gemini.py`, each using that vendor's official SDK.
  These adapters are the only modules allowed to import an LLM SDK.
- Providers with an OpenAI-compatible API and no official SDK of their own
  (DeepSeek, local open-source models served by Ollama or vLLM) go through
  the `openai` SDK with a configured base URL, in one shared adapter. No
  hand-rolled HTTP clients for LLM APIs.
- Provider and model come from `LLM_PROVIDER` and `LLM_MODEL`. The default
  is Anthropic `claude-opus-5-5`. Changing the default model is an owner
  decision, not a cost optimisation an agent makes.
- Input (AI-1, AI-2): the owner's free text in a tagged block marked as
  data, the current profile, and the lists of available source IDs with
  names and of known topics. Never feed content (headlines, excerpts,
  authors, links) and never Telegram IDs.
- Output is structured: the shared Pydantic schema `PreferenceProfile`
  (version 1):

  ```
  PreferenceProfile {
    version: 1
    query: str                       # <= 300 chars, natural language, used for retrieval
    topics: [ { name: str, weight: float } ]   # <= 20; weight -1.0 .. 1.0
    include_keywords: [str]          # <= 30, each <= 60 chars
    exclude_keywords: [str]          # <= 30, each <= 60 chars
    preferred_sources: [int]         # existing source IDs only
    muted_sources: [int]             # existing source IDs only
    preferred_authors: [str]         # exact feed author names, <= 20
    muted_authors: [str]             # exact feed author names, <= 20
    blocklist_enabled: bool          # FLT-1 default blocklist
    max_items: int                   # 5 .. 30
    freshness_hours: int             # 12 .. 72
  }
  ```

  Unknown fields are rejected (`extra="forbid"`). For Claude, use
  `client.messages.parse()`; check `stop_reason` before reading content
  and treat `refusal` as a failure.
- Validation (AI-3), in pure code after parsing: schema limits, source IDs
  that exist, no markup in strings. Then build a plain-text summary of
  what changed. The owner confirms with a button before the profile is
  saved as a new version. Invalid output or a cancel changes nothing.
- Buttons (topics, mute, prefer) edit the profile directly in code,
  without the LLM.
- Prompts are Markdown files in `core/preferences/prompts/`, named
  `preference_parser_vN.md`. The `PROMPT_VERSION` constant selects one. A
  new version is a new file; old files stay. Each saved profile version
  records the prompt version and model.
- One call per preference update (AI-5). SDK retries only.
- Never log the free text or the profile content (OWN-4).
- Tests use `FakePreferenceParser`. A live run is manual, needs a key, and
  is recorded in the issue or PR with token usage.
