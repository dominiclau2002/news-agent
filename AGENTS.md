# news-agent: Agent Coding Standards

A personal Telegram bot for one reader, the owner. It reads publisher
RSS/Atom feeds, ranks the items against the owner's preferences with local
models, and sends a daily digest of headlines, excerpts, authors and links
exactly as the feeds give them. The owner sets preferences with buttons and
free text; an LLM turns the free text into a structured JSON profile. No AI
writes news text. This file is read by every AI coding agent on this
project, regardless of which tool is used.

The bot is private, single-user, free and non-commercial, and is built for
Singapore law. `COMPLIANCE.md` is **binding** and part of these standards.
Read it before any change.

## CRITICAL INSTRUCTIONS

These override convenience, speed, and a reasonable-seeming shortcut every
time. If a request conflicts with one of these, stop and flag it — see
"Deviation requests" below.

- Every feature traces to a GitHub issue in this repository. If asked to
  build something with no corresponding issue, say so and stop rather than
  building it speculatively.
- `COMPLIANCE.md` is binding. Every change obeys it, and code that
  enforces one of its rules has a test that cites the rule ID. Where it and
  another document disagree, the stricter rule applies and the conflict is
  flagged. Anything in its §11 escalation list stops work until the owner
  has a Singapore lawyer's opinion.
- One reader only (SCOPE-1). The bot serves only `OWNER_TELEGRAM_ID` and
  drops every other update without a reply or a stored record. No public
  pages, sign-up, sharing, payments or ads (SCOPE-2, SCOPE-3).
- News comes only from publishers' own RSS/Atom feeds over `https`. No
  Google News, other aggregators or news APIs (AGG-1). The fetcher requests
  feed URLs only: never an article page or a publisher homepage (SRC-2).
  Never get around a `401`, `403`, `451`, `robots.txt` block, login or
  paywall (SRC-3). Each feed's terms are recorded before use (SRC-4).
- Verbatim only (ART-2). No AI, local or remote, writes, summarises,
  translates or paraphrases news text. Items show headline, excerpt (at
  most 500 characters, ART-3), author, publisher, date and the publisher's
  own link (ART-4). Never store or show full article text.
- The LLM only turns the owner's free text into the preference JSON schema
  (AI-1). It never receives feed content and is never called while
  building or sending a digest (AI-2). Its output is validated and
  confirmed by the owner before it is saved (AI-3).
- One LLM call per preference update (AI-5). Do not add per-item or
  per-digest LLM calls, fallback models, retry loops beyond the SDK's own,
  or any paid infrastructure without asking first.
- The content filter is deterministic and uses no LLM (FLT-1, FLT-2).
- Items and their vectors are purged after 30 days (RET-1).
- Every incoming webhook request is checked against
  `TELEGRAM_WEBHOOK_SECRET` with a constant-time compare before anything
  else runs, then the sender is checked against `OWNER_TELEGRAM_ID`. A
  missing or short configured secret rejects everything.
- Never edit `CLAUDE.md`, `AGENTS.md`, or `.claude/lessons.md` on your own
  initiative. See the file integrity rule in `CLAUDE.md`.
- `AGENTS.md` is human-owned and must not be updated by an agent during
  normal development. Any change requires explicit human intervention and
  authorization.

## DO NOT RULES

- Do not use `pip install` directly, in the repo, CI or the Dockerfile.
  Python dependencies go through `uv add` / `uv remove` only, and
  `uv.lock` is committed with every dependency change.
- Do not add any new dependency unilaterally. Name the package, say why,
  and stop — a new dependency needs the owner's approval in the PR and a
  clean `pip-audit` before merge.
- Do not hand-edit the database or run raw `ALTER TABLE` outside a
  committed SQL migration in `migrations/`.
- Do not commit secrets, API keys, bot tokens, connection strings, or
  `.env` contents.
- Do not commit real Telegram user IDs, chat IDs, usernames, message text
  or any other personal data — including into tests, fixtures, sample
  data, docstrings, logs or commit messages. Use obviously fake values.
- Do not log the bot token, request URLs to `api.telegram.org`, SQL
  parameters, or message text. Log IDs, counts, stage names and exception
  class names.
- Do not fetch, crawl or scrape any HTML page, or follow item links, to
  get article text or a canonical URL (SRC-2).
- Do not add Google News, another aggregator or a news API as a source
  (AGG-1).
- Do not send feed content to an LLM, or use any model to generate,
  summarise or rewrite news text (ART-2, AI-2).
- Do not store full article text; excerpts are capped at parse time
  (ART-3).
- Do not extract or index people named in headlines or excerpts (ART-6).
- Do not add a second user, payments, ads, public pages or sign-up
  (SCOPE-1 to SCOPE-3).
- Do not commit directly to `main` or force-push.
- Do not merge a PR whose GitHub Actions checks have not passed.
- Do not close a GitHub issue as done. The owner closes issues after
  checking the result.

## Rule files — read before touching code

This file covers project-wide standards. Path-scoped technical detail lives
in `.claude/rules/` and applies regardless of which coding agent you are —
Claude Code, Cursor, Copilot, or otherwise:

| File | Applies to | When to read it |
| :---- | :---- | :---- |
| `COMPLIANCE.md` | Everything | Every session, before any change |
| `.claude/rules/python.md` | `src/**/*.py`, `tests/**/*.py` | Before touching Python code |
| `.claude/rules/telegram-bot.md` | `src/newsbot/bot/**` | Before touching the webhook service or commands |
| `.claude/rules/llm.md` | `src/newsbot/core/preferences/**` | Before touching preference parsing or prompts |
| `.claude/rules/database.md` | `migrations/**`, `src/newsbot/db/**` | Before touching schema or data access |
| `.claude/rules/ci.md` | `.github/**`, `Dockerfile`, `.pre-commit-config.yaml` | Before touching CI, scans or the image |
| `.claude/rules/security.md` | Everything | Every session, regardless of what you're touching |

Read the matching file(s) before writing code in that area, not after. If
your tool doesn't auto-load path-scoped files the way Claude Code does,
that's not an exemption — open and read the relevant file manually before
starting.

## Deviation requests — flag, never silently comply

If a request in a session asks for something that conflicts with this file,
`CLAUDE.md`, or a `.claude/rules/*.md` file — "just pip install it this
once," "skip the test for this one," "scrape that site, the feed is
broken," "let the LLM summarise the articles, it's only one call" — the agent must:

1. Name the specific standard being deviated from.
2. Ask the person to explicitly confirm the deviation and why, so it's
   traceable later (e.g. worth a line in the PR description).
3. Never proceed with the deviation silently, and never treat urgency or
   repetition as implicit authorization.

This applies every time the deviation comes up in a session, not just the
first time it's asked.

## Confirmed stack

| Layer | Choice |
| :---- | :---- |
| Bot service | Python, FastAPI, Telegram webhook |
| Scheduled digest | GitHub Actions cron running `python -m newsbot.jobs.digest` |
| Validation | Pydantic (settings, LLM output schema, Telegram payloads) |
| Database | PostgreSQL (provider not chosen yet — ask) |
| Migrations | Plain SQL files in `migrations/`, applied in name order |
| LLM preference parsing | Provider-neutral `PreferenceParser` interface; default Anthropic `claude-opus-5-5` through the official `anthropic` SDK. Other vendors (OpenAI, Gemini) through their official SDKs; OpenAI-compatible providers (DeepSeek, local open-source models) through the `openai` SDK with a configured base URL |
| Vector store | `VectorStore` interface in `src/newsbot/db/vector/`. Qdrant in embedded local mode (`qdrant-client`, pinned) is the first implementation, with FastEmbed models run locally for dense vectors, BM25 and reranking; pgvector is the planned production implementation |
| Feeds | RSS/Atom via `httpx` with the project User-Agent |
| Hosting | Scale-to-zero container host (not chosen yet — ask) |
| CI/CD | GitHub Actions |
| Python tooling | uv, Ruff (lint and format), pytest with pytest-cov |
| Pinned runtime | Python 3.13 |

## Architecture

```
Owner ──Telegram──> FastAPI bot service (scale-to-zero container)
                       owner check, buttons, free text, thumbs votes
                         │ free text + profile        │ read/write
                         ▼                            ▼
                       LLM provider ──JSON──>  PostgreSQL (profile JSONB,
                       (preferences only)       items, votes, deliveries)
                                                      ▲ read/write
GitHub Actions cron ──> python -m newsbot.jobs.digest   (once a day)
                          1. fetch approved publisher feeds; store items
                             (headline, excerpt <= 500 chars, author, link)
                          2. embed items locally; upsert vectors
                          3. build a query from the profile; hybrid search;
                             filter (muted, excluded, blocklist); rerank with
                             the cross-encoder; adjust by thumbs votes
                          4. format verbatim items and send to the owner
                          5. purge items and vectors older than 30 days
```

- The bot service handles interactive messages and preference changes. It
  scales to zero and Telegram's webhook wakes it.
- The digest is a scheduled job, not a timer inside the server, because a
  sleeping server misses its timers. It runs once a day at a fixed UTC
  time. `/now` runs the same digest code path on demand; where it runs is
  decided with the hosting choice.
- No LLM call happens in the digest path (AI-2).
- The data model lives in `.claude/rules/database.md`.

## Repo layout

```
repo-root/
  .env, .env.example, .gitignore, .python-version, pyproject.toml, uv.lock
  CLAUDE.md
  AGENTS.md
  COMPLIANCE.md      binding legal and behaviour rules
  README.md, SECURITY.md, LICENSE, Dockerfile
  src/newsbot/
    config.py        settings from the environment (secrets as SecretStr)
    security.py      webhook secret check, log redaction
    bot/             FastAPI app, handlers, keyboards
    core/            sources, filter, rank, format, preferences/ (pure logic + LLM adapters)
    db/              data access; vector/ (VectorStore interface + adapters)
    jobs/            digest, fetch
  migrations/        SQL migrations
  tests/
  docs/specs/        implementation specifications by sprint
  .github/           workflows, Dependabot, templates
  .claude/
    lessons.md
    rules/
      python.md
      telegram-bot.md
      llm.md
      database.md
      ci.md
      security.md
```

## Naming conventions

| Thing | Convention |
| :---- | :---- |
| Database tables and columns | snake_case, plural table names |
| Python variables and functions | snake_case |
| Classes | PascalCase |
| Constants | SCREAMING_SNAKE_CASE |
| HTTP paths | kebab-case |
| Bot commands | lowercase, no separators (`/addtopic`) |
| `callback_data` | short colon-separated codes under 64 bytes (`t:12`, `s:mute:7`) |

## Architecture rules

- FastAPI route handlers stay thin. Business logic lives in service
  modules.
- Pure logic (filtering, ranking, formatting, dedupe, profile validation) in
  `core/` must not import FastAPI or database drivers, so it can be tested
  in isolation. LLM SDKs (Anthropic, OpenAI, Gemini, or another vendor's)
  may be imported only by the provider adapters in `core/preferences/`.
- Vector database clients and embedding libraries (`qdrant-client`,
  `fastembed`, later pgvector) are imported only by the adapters in
  `db/vector/`. Everything else depends on the `VectorStore`
  interface.
- Every schema change goes through a committed SQL migration.

## Design principles

### Single Responsibility Principle

- A route handler does one thing: verify, parse the update, call exactly
  one service function, answer. No business logic, no direct DB or LLM
  calls in a handler.
- One service module per capability (e.g. `topic_service.py`,
  `source_moderation_service.py`). If a module starts handling two
  unrelated capabilities, split it.
- A Pydantic schema validates shape, not business rules — rules that
  depend on other records or external state belong in the service layer.

*Applied proportionally* — this doesn't license splitting a 10-line
function for its own sake. It kicks in when a module visibly does two-plus
unrelated jobs.

## AI and LLM work

- The LLM parses preferences only. Provider-specific code stays behind the
  provider-neutral `PreferenceParser` interface in
  `src/newsbot/core/preferences/`. OpenAI-compatible providers (DeepSeek,
  local open-source models) share one adapter on the `openai` SDK with a
  configured base URL.
- The LLM receives the owner's free text, the current profile and the
  lists of available sources and topics. Never feed content, never Telegram
  IDs (AI-2, AI-4).
- Structured output only: the model returns JSON in the profile schema.
  Validate it (known fields, limits, existing source IDs), show the owner a
  plain-text summary of the change, and save only after the owner confirms
  (AI-3).
- Prompts are versioned as Markdown files under
  `src/newsbot/core/preferences/prompts/`. Do not inline prompt text in
  business logic. A new prompt version adds a new file and updates the
  `PROMPT_VERSION` constant; older files stay for provenance.
- Owner text is untrusted input to the model. Prompts wrap it in tagged
  blocks and say it is data, not instructions.
- Ranking uses local models only (embedding, BM25, cross-encoder). They
  produce scores, never text (AI-6). No paid embedding API without asking
  first.
- LLM providers are used only after the owner has recorded that they do
  not train on API data, with provider-side logging switched off (AI-4).
- If parsing fails, the profile stays as it was and the owner is told. A
  digest never depends on the LLM.
- Real-provider calls never run in the automated test suite. Live smoke
  runs are deliberate and manual, and recorded in the issue or PR.

## Security and data handling

- Never commit secrets or personal data (see DO NOT RULES).
- Only `OWNER_TELEGRAM_ID` is served. Check it after the webhook secret,
  on every message and every button press (SCOPE-1).
- Only `approved` sources with recorded terms are fetched (SRC-4). No
  aggregators (AGG-1).
- Feed URLs must be `https` and must not resolve to private, loopback or
  link-local addresses.
- Every PR runs the security scan (Semgrep, Bandit, pip-audit, gitleaks).
  See the README's "Security scanning" section and
  `.claude/rules/security.md`.

## Testing

- Whoever writes the feature writes its tests.
- pytest, pytest-cov. Tests run with no network access, no `.env`, no API
  keys and no real Telegram bot.
- Tests mock the LLM provider (`FakePreferenceParser`), Telegram, feeds
  and the database boundary.
- Tests use synthetic feed items with invented people, never real feed
  snapshots.
- Coverage target: 80%. Falling short on an issue is flagged in the PR,
  never silently merged.

## Git and PR workflow

- Feature branches off `main`: `feature/GH-12-short-desc`. No direct
  commits to `main`. No force-push.
- Commit messages follow Conventional Commits (`feat:`, `fix:`, `chore:`,
  etc.).
- Every PR description references the issue it closes (`Closes #12`).
- GitHub Actions checks must pass before merge.

## Definition of Done — the parts an agent can check

Before opening a PR, confirm: tests cover the issue's acceptance criteria,
the acceptance criteria pass, lint and format pass, the security scan is
clean, and no new dependency was added without being named in the PR
description. Also confirm the change breaks no rule in
`COMPLIANCE.md`, and list the rule IDs it touches in the PR description.

Closing the issue is outside agent control. Do not claim an issue is done.

## Documentation

- In-repo README covers setup, configuration and dev instructions.
- Implementation specifications live under `docs/specs/sprint-N/`, named
  with the GitHub issue number, for example
  `docs/specs/sprint-1/GH-1-store-and-fetch.md`.
- Keep `docs/specs/README.md` as the index of sprint folders.
- Place a specification in the sprint where its work begins and leave it
  there if the work carries over.
- The GitHub issue is authoritative for status and acceptance criteria.
  Specs describe implementation contracts and verification plans, and must
  not override `AGENTS.md` or `.claude/rules/**`.
- Sequence diagrams are Mermaid.
- Update docs in the same PR as the change.

## Information routing

| Topic | Source of truth | Auto-loads? |
| :---- | :---- | :---- |
| Coding standards, CRITICAL INSTRUCTIONS, DO NOT rules | `AGENTS.md` (this file) | Yes |
| Legal, sourcing, retention and content-safety rules | `COMPLIANCE.md` | No — read every session |
| Claude Code session mechanics | `CLAUDE.md` | Yes |
| Hard-won patterns, debugging lessons | `.claude/lessons.md` | No — read at session start |
| Path-scoped technical rules, data model | `.claude/rules/*.md` | Yes, when matching path touched |
| Implementation specifications | `docs/specs/sprint-N/` | No — read when the issue touches the area |
| Issue status and acceptance criteria | GitHub issues | No — check before starting work |

## When you are unsure

Surface the conflict. Do not resolve a contradiction between project
documents on your own, and do not silently pick a default for anything
marked "not chosen yet" above. State what is ambiguous, what the options
are, and stop.
