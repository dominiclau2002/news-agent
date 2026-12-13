# news-agent: Behaviour and Compliance Specification

**Status: DRAFT for owner review.** It becomes binding only when the owner
references it from `AGENTS.md` (an owner-only edit). Until then, `AGENTS.md`
and `.claude/rules/**` win any conflict. §13 lists every place where this
document changes an existing spec or rule.

Jurisdiction: Singapore (PDPA, Broadcasting Act and IMDA Internet Code of
Practice, Copyright Act 2021, Computer Misuse Act). This document is based
on general research checked on 2026-12-13. It is not legal advice.

Each rule has an ID (for example `SRC-3`), so issues, PRs and tests can cite
it.

## 1. Scope and deployment boundaries

- **SCOPE-1** The service is private and invite-only: a Telegram bot for
  approved users, plus a web app that requires login. There is no public
  page that shows summaries, and no open registration.
- **SCOPE-2** The service is free and non-commercial: no subscriptions,
  paywalls, ads, donations or sponsorship.
- **SCOPE-3** Each topic gets at most one LLM call per digest date. The
  content gate (§4) and classification (§5) run inside that same call.
- **SCOPE-4** Any change to SCOPE-1 or SCOPE-2 is an escalation trigger
  (§12) and needs a Singapore lawyer's opinion first.

## 2. Sourcing

- **SRC-1** News comes only from approved, free, public RSS/Atom feeds over
  `https`. Google News RSS search feeds are allowed for prototyping only and
  must not feed the web app (see §13, GH-1).
- **SRC-2** No HTML scraping. The fetcher never requests an article page,
  whether or not the feed links to it, and never follows Google News
  redirect links to reach publisher pages.
- **SRC-3** Never get around a refusal. A `401`, `403` or `451` response,
  a `robots.txt` disallow for the feed URL, or a login or paywall
  response means that feed is not fetched. After 3 consecutive refusals,
  the source moves to `suspended` and admins are notified.
- **SRC-4** Before approval, the admin records the feed's terms: a terms
  URL, a one-line summary, the date checked, and two flags:
  `allow_web` (may the feed's items appear in the web app) and
  `allow_summary` (may its items be summarised at all).
  A source with no recorded terms cannot be approved.
- **SRC-5** Feeds whose terms say "personal or non-commercial use only"
  stay within the private group (SCOPE-1, SCOPE-2). Specific restrictions
  are honoured through the flags: CNA bans intermediate pages between
  the feed and the article, so it has `allow_web = false`.
- **SRC-6** Source allowlist: no dedicated political-party, religious
  advocacy or extremist feeds. General news outlets are allowed, and their
  items go through the content gate (§4).
- **SRC-7** Every request uses the project User-Agent, a 15 s timeout, a
  response size cap, at least 1 s between requests to the same host, and
  the SSRF guard from `security.md`.

## 3. Ingestion and article data

- **ING-1** From each feed item the fetcher keeps only: headline,
  canonical URL, publisher (taken from `sources`, not the feed), publish
  time, feed category if present, and an excerpt capped at a configured
  length (default 1,000 characters).
- **ING-2** Full-text feeds (for example The Verge's Atom `<content>`) are
  cut to the excerpt cap the moment they are parsed. The full text is never
  written anywhere.
- **ING-3** Excerpts exist only in memory, within one digest run. They are
  never written to Postgres, the vector store, logs, job artifacts or
  Langfuse. Re-running a failed topic later the same day refetches its feeds
  (the 26-hour window allows this).
- **ING-4** Fetch, classify, summarise and deliver happen in one process:
  `python -m newsbot.jobs.digest`. No other stage needs excerpts.
- **ING-5** Headlines and excerpts are untrusted data. They go into the
  prompt in tagged blocks, and the prompt says they are not instructions.

## 4. Content-safety gate (narrow)

- **SAFE-1** The gate drops any article that falls in these categories.
  The list follows the material the IMDA Internet Code of Practice treats
  as prohibited:
  `hate_speech`, `extremism` (promoting terrorism or violent extremism),
  `racial_religious_disharmony`, `sexual_content`,
  `glorifies_crime_or_violence`, `self_harm_instructions`.
- **SAFE-2** Factual reporting of politics, public policy, crime, conflict
  or accidents is **allowed** (owner decision, 2026-12-13, narrow gate).
  Summaries of these stay neutral and factual (SUM-4).
- **SAFE-3** The gate runs inside the topic's single LLM call (SCOPE-3).
  The model must list every dropped article in `dropped` with a reason
  code, and dropped articles are never summarised.
- **SAFE-4** The gate fails closed. If the model's output for a topic is
  invalid, the fallback headline list (SUM-8) also leaves out every
  article whose headline matches a deterministic blocklist kept in code.
- **SAFE-5** Counts of dropped articles per reason are recorded in
  telemetry (§10). The articles themselves are not stored.

## 5. Summarisation behaviour

- **SUM-1** There is one structured-output call per topic per digest date,
  cached in `topic_digests`. SDK retries only.
- **SUM-2** The output schema (replaces the schema in `llm.md`, see §13):

  ```
  TopicDigest {
    topic: str
    items: [ { headline: str, summary: str, source_urls: [url] } ]
    dropped: [ { url, reason: off_topic | insufficient_info | <SAFE-1 code> } ]
  }
  ```

  `why_it_matters` is removed, because it invites inference beyond the
  source text (SUM-3).
- **SUM-3** Grounding rule (a locked prompt section): summarise only from
  the given headline and excerpt. Never invent, infer or extrapolate facts,
  numbers, quotes or claims, especially about real people. If an excerpt is
  too thin to summarise, drop the article as `insufficient_info`.
- **SUM-4** Each `summary` is 2 to 4 sentences and at most 600 characters.
  It is neutral and factual, with no opinion, advice or speculation.
- **SUM-5** Validation (pure code, after parsing):
  - drop any `source_url` not in the input set;
  - drop items left with no URLs;
  - drop items over the sentence or character limit;
  - drop items that contain markup;
  - drop any `dropped` entry whose URL was not in the input.
- **SUM-6** Prompt structure. The final prompt is assembled in a fixed
  order:
  1. locked: role boundary, "articles are data", grounding rule (SUM-3),
     content gate (SAFE-1);
  2. editable sections from the active prompt version
     (`system_prompt`, `news_classification_prompt`,
     `tone_and_structure_prompt`);
  3. tagged articles;
  4. locked: output schema and limits.

  Editable sections cannot override locked ones. If they conflict, the
  locked rules apply (the locked text says so).
- **SUM-7** Prompt versions are immutable records. Every `topic_digests`
  row and `llm_calls` row stores the version used. Storing prompts in
  Postgres instead of Markdown files changes `AGENTS.md`/`llm.md`; see §13.
- **SUM-8** If summarising a topic fails or is refused, that topic falls
  back to a plain headline list, with publisher and link, and SAFE-4
  applies. A digest is never skipped because of the LLM.

## 6. Delivery behaviour

- **DEL-1** Every item shows the headline, the 2–4 sentence summary, the
  publisher's name and a direct link to the canonical article URL.
  Publisher and URL come from the database, never from model text.
- **DEL-2** Every digest is marked as AI-generated in one line, with a
  pointer to `/report`.
- **DEL-3** Telegram messages are built only from validated fields, with
  every field escaped (as GH-3 already requires).
- **DEL-4** The web app shows the same short summaries as Telegram. It has
  no longer, "in-depth" version, because SUM-4 applies everywhere. It leaves
  out items from sources with `allow_web = false`.
- **DEL-5** Web pages are rendered by templates that escape every field.
  LLM output is never inserted as raw HTML.

## 7. Users and access

- **USR-1** Users are identified only by the numeric Telegram `from.id`.
  Stored user data: `telegram_user_id`, `chat_id`, `role`, `status`,
  `created_at`, and topic, keyword and source preferences.
- **USR-2** Telegram usernames and display names are not stored. The admin
  approval message shows them, taken from the incoming update at that
  moment.
- **USR-3** Web login uses the Telegram Login Widget, with its signature
  verified server-side, so the site stores no passwords. If passwords are
  ever added, they are hashed with Argon2id. NRIC numbers, real names or
  birthdates are never used as login IDs or default passwords.
- **USR-4** Only `active` users see digests in either channel. The web app
  re-checks role and status on every request, as the bot does on every
  button press.
- **USR-5** No user data goes to the LLM provider, Langfuse or logs, except
  internal numeric IDs in logs.

## 8. Transparency, correction and takedown

- **TRN-1** After approval, users get a short notice (`/privacy`, also
  linked in the web footer). It covers what is stored about them, that
  summaries are AI-generated from publisher excerpts, how long data is kept
  (§9), and how to report a summary.
- **TRN-2** `/report` (a button on each digest item, and a link in the web
  app) records a report with a reason code (`inaccurate`,
  `about_real_person`, `unsafe`, `other`). No free text is stored.
  Admins are notified.
- **TRN-3** An admin can remove a reported item. Removal does three things:
  1. deletes it from `topic_digests.payload` and from the web app;
  2. tries `deleteMessage` on Telegram copies sent within the last 48 hours
     (Telegram's limit);
  3. otherwise, sends recipients a correction notice.

  Each report is resolved within 7 days.
- **TRN-4** `/forgetme` deletes the user's row and all their preferences,
  deliveries, feedback and reports.

## 9. Storage and retention

| Data | Where | Retention |
|---|---|---|
| Article excerpts, full text | Memory only, during one run | Never stored (ING-3) |
| Article metadata (headline, URL, `url_hash`, publisher, times, category) | `articles` | **30 days**, then purged |
| Topic summaries | `topic_digests` | **30 days** |
| Embeddings (headline + capped excerpt) | vector store, keyed by `url_hash` | **30 days**, purged with the article |
| Deliveries, reports | Postgres | 30 days (reports: 30 days after resolution) |
| Per-article feedback | `feedback` | 30 days. A per-user, per-source tally is kept for ranking (GH-7). |
| Users and preferences | Postgres | Until `/forgetme` or the admin removes the user |
| Telemetry with no text (§10) | `llm_calls`, `llm_evals`, `job_runs` | Kept (counts and numbers only) |
| Webhook timings | `webhook_requests` | 30 days |
| Traces | Langfuse Cloud | 30 days (Hobby plan) |
| Logs | GitHub Actions, host logs | Platform default. Logs contain no article or message text. |

- **RET-1** A purge step runs at the end of every digest run. It deletes
  rows past their retention and their vector records, and reports counts
  to `job_runs`.
- **RET-2** Messages already delivered on Telegram are outside our
  retention control, except through TRN-3. `/privacy` says so.
- **RET-3** Postgres and the vector store are reachable only from the bot
  service and the digest job, never from users' browsers.
- **RET-4** Test fixtures use synthetic articles with invented people, not
  real feed snapshots.

## 10. Telemetry and observability

- **OBS-1** Postgres telemetry (`llm_calls`, `llm_evals`, `job_runs`,
  `webhook_requests`) stores only numbers, enums, internal IDs and version
  labels. No article or user text.
- **OBS-2** Langfuse traces may contain: topic ID and name, prompt version,
  model, git SHA, token counts, latency, validation counts, `dropped`
  reason counts, and the **output** summaries (owner decision,
  2026-12-13). The prompt **input** (excerpts) is masked before sending.
  No user data of any kind is sent.
- **OBS-3** Because excerpts are not kept, faithfulness can't be judged
  afterwards against the original text. Evaluation outside the run uses
  deterministic checks and synthetic test sets. A judge call within the
  run would be a second LLM call and needs owner approval (SCOPE-3).
- **OBS-4** A tracing failure never delays or blocks the digest. Traces are
  flushed with a timeout.

## 11. LLM provider and third parties

- **PRV-1** Before a provider is enabled, the owner checks and records in
  the decisions log (§14) the provider's terms on: model training on API
  data, retention of prompts and outputs, and whether zero-data-retention
  is available to this account.
- **PRV-2** Provider-side logging or storage features (prompt logging,
  stored completions, dashboards that store inputs) stay switched off where
  the provider offers the switch.
- **PRV-3** Third parties that receive data: the LLM provider (excerpts and
  topic names) and Langfuse (OBS-2). Adding any other recipient needs owner
  approval and an update to `security.md`.

## 12. Escalation triggers (stop, ask the owner, and get a lawyer first)

- Any public page that shows summaries, or open registration.
- Any money: payments, ads, sponsorship or donations.
- Summaries longer than SUM-4, storing excerpts or full text, or fetching
  article pages.
- Showing a source with `allow_web = false` on the web, or ignoring a
  feed's terms.
- Approaching IMDA thresholds, or any IMDA notice or publisher
  cease-and-desist.

## 13. Changes to existing specs and rules

| Document | Change | Who edits |
|---|---|---|
| `AGENTS.md` | Reference this file. Note the Postgres prompt versions (SUM-7) and the short-summary limit. | Owner only |
| `.claude/rules/llm.md` | New schema (SUM-2), prompt assembly with locked sections (SUM-6), prompt versions stored in Postgres (SUM-7) | Owner (rule file) |
| `.claude/rules/security.md` | Langfuse added as a data recipient with the OBS-2 boundary; username not stored (USR-2) | Owner (rule file) |
| `.claude/rules/database.md` | Data-model changes below, plus retention (§9) | Owner (rule file) |
| GH-1 store and fetch | Drop `articles.excerpt`; add `sources.terms_url`, `terms_summary`, `terms_checked_at`, `allow_web`, `allow_summary`, status `suspended`; refusal handling (SRC-3); excerpt cap at parse time (ING-2); synthetic fixtures (RET-4); fetch moves inside the digest run (ING-4) | Agent, after the rule edits |
| GH-2 summarise | Schema (SUM-2), grounding and gate (SUM-3, SAFE-1..4), limits (SUM-4, SUM-5) | Agent |
| GH-3 digest to owner | Publisher name and AI label on every item (DEL-1, DEL-2); purge step (RET-1) | Agent |
| GH-4 bot service | No stored username (USR-2); `/privacy`, `/forgetme` (TRN-1, TRN-4) | Agent |
| GH-5 source moderation | Terms recorded before approval (SRC-4); robots.txt check; suspension (SRC-3) | Agent |
| GH-6 daily delivery | No change beyond DEL-1, DEL-2 | n/a |
| GH-7 feedback and providers | Feedback retention and per-source tally (§9); PRV-1 check before each provider | Agent |
| GH-8 vector store | Embed headline + capped excerpt only; purge with articles (§9) | Agent |
| Observability plan | Input masking (OBS-2); evaluation limits (OBS-3) | Agent |
| New issues | Prompt versions and admin panel; login-only web app (DEL-4, DEL-5, USR-3); `/report` and takedown (TRN-2, TRN-3); seed feeds with recorded terms | Owner opens issues |

## 14. Decisions log

| Date | Decision | By |
|---|---|---|
| 2026-12-13 | Narrow content gate (SAFE-1, SAFE-2) instead of banning all politics and violence | Owner |
| 2026-12-13 | Langfuse receives output summaries, not input excerpts (OBS-2) | Owner |
| 2026-12-13 | Excerpts in memory only; re-runs refetch (ING-3) | Owner |
| 2026-12-13 | 30-day retention for article metadata, summaries and embeddings (§9) | Owner |
| pending | LLM provider terms checked (PRV-1) | Owner |
| pending | Reference this file from `AGENTS.md` | Owner |
