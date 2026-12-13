---
paths:
  - "src/newsbot/core/summarize/**"
---

- Everything provider-specific lives behind the `Summarizer` protocol in
  `core/summarize/base.py`. Adapters: `claude.py` (default), and later
  `openai.py`, `gemini.py`, each using that vendor's official SDK. These
  adapters are the only modules allowed to import an LLM SDK.
- Providers with an OpenAI-compatible API and no official SDK of their own
  (DeepSeek, local open-source models served by Ollama or vLLM) go through
  the `openai` SDK with a configured base URL, in one shared adapter. No
  hand-rolled HTTP clients for LLM APIs.
- Provider and model come from `LLM_PROVIDER` and `LLM_MODEL`. The default
  is Anthropic `claude-opus-5-5`. Changing the default model is an owner
  decision, not a cost optimisation an agent makes.
- Prompts are Markdown files in `core/summarize/prompts/`, named
  `topic_digest_vN.md`. The `PROMPT_VERSION` constant selects one. A new
  version is a new file; old files stay.
- Output is structured: the shared Pydantic schema
  `TopicDigest { topic, items: [ { headline, summary, why_it_matters,
  source_urls[] } ] }`. For Claude, use `client.messages.parse()`; check
  `stop_reason` before reading content and treat `refusal` as a failure.
- After parsing: drop any `source_url` not in the input set, drop items
  left with no URLs.
- One call per topic per digest date; results are cached in
  `topic_digests` with the model and prompt version. SDK retries only.
- Article text goes in tagged blocks (`<article url="...">...</article>`)
  and the prompt states it is data, not instructions. Each article is
  capped at a configured length, and the cut is logged with counts only.
- Failure or refusal for a topic means that topic falls back to a headline
  list. Never skip the digest.
- Tests use `FakeSummarizer`. A live run is manual, needs a key, and is
  recorded in the issue or PR with token usage.
