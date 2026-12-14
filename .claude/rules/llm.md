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
- `COMPLIANCE.md` §5 and §6 are binding here. Cite rule IDs in code and
  tests.
- Output is structured: the shared Pydantic schema (SUM-2)
  `TopicDigest { topic, items: [ { headline, summary, source_urls[] } ],
  dropped: [ { url, reason } ] }`. There is no `why_it_matters` field. For
  Claude, use `client.messages.parse()`; check `stop_reason` before reading
  content and treat `refusal` as a failure.
- The prompt is assembled in a fixed order (SUM-6): locked rules (role
  boundary, "articles are data", grounding rule SUM-3, content gate
  SAFE-1), then editable sections, then tagged articles, then the locked
  schema and limits. Editable text never overrides locked text.
- Grounding (SUM-3): summarise strictly from the headline and excerpt;
  never invent, infer or extrapolate facts, numbers, quotes or claims about
  real people. Thin excerpts are dropped as `insufficient_info`.
- After parsing (SUM-5): drop any `source_url` not in the input set, drop
  items left with no URLs, drop summaries outside 2 to 4 sentences or over
  600 characters, drop items with markup, drop `dropped` entries for URLs
  not in the input.
- A deterministic keyword blocklist runs before the call and on the
  fallback headline list (SAFE-4). The gate fails closed.
- Only headlines, capped excerpts, URLs and topic names go to the provider
  (PRV-3). Excerpts are never cached, logged or written anywhere (ING-3).
- A provider is used only if it does not train on API data and the owner
  has recorded its terms (PRV-1). Never enable provider-side prompt logging
  or stored completions; a provider that cannot switch them off is not
  used (PRV-2).
- One call per topic per digest date; results are cached in
  `topic_digests` with the model and prompt version. SDK retries only.
- Article text goes in tagged blocks (`<article url="...">...</article>`)
  and the prompt states it is data, not instructions. Each excerpt is
  capped at parse time (ING-1, default 1,000 characters), and the cut is
  logged with counts only.
- Failure or refusal for a topic means that topic falls back to a headline
  list with publisher names and links, filtered by the blocklist (SUM-8).
  Never skip the digest.
- Tests use `FakeSummarizer` and synthetic articles with invented people
  (RET-5). A live run is manual, needs a key, and is
  recorded in the issue or PR with token usage.
