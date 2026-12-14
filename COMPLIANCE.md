# news-agent: Compliance and Behaviour Specification

**Status: BINDING.** The owner adopted this document on 2026-12-14. It is
referenced from `AGENTS.md` and `CLAUDE.md` as a CRITICAL standard. Every
agent and every contributor follows it on every change.

- Where this document and another project document disagree, the
  **stricter** rule applies, and the conflict is flagged to the owner.
- A request to break a rule here is a deviation request (see `AGENTS.md`):
  name the rule ID, ask the owner to confirm, and never proceed silently.
- Agents never edit this file on their own initiative (see the file
  integrity rule in `CLAUDE.md`). Changes come from the owner.

Jurisdiction: Singapore (PDPA, Broadcasting Act and the IMDA Internet Code
of Practice, Copyright Act 2021, Computer Misuse Act). This document is based
on general regulatory research checked in December 2026. It is **not legal
advice**. Any escalation trigger in §13 needs a Singapore lawyer's opinion
first.

Each rule has an ID (for example `SRC-3`), so issues, PRs, code comments and
tests can cite it.

## 1. Scope and deployment boundaries

- **SCOPE-1** The service is private and invite-only: a Telegram bot for
  users on the approved allowlist, plus (later) a web app that requires
  login. There is no public page that shows summaries, and no open
  registration. New users start as `pending` until an admin approves them.
- **SCOPE-2** The service is free and non-commercial: no subscriptions,
  fees, paywalls, ads, donations, sponsorship or any other monetisation.
- **SCOPE-3** Each topic gets at most one LLM call per digest date. The
  content gate (§5) and the grounding rules (§6) run inside that same call.
- **SCOPE-4** The service stays clear of IMDA registration and licensing
  triggers: it stays free (so it is not a subscription online newspaper)
  and private and small (far below the Online News Licensing Scheme
  thresholds). Growth towards any threshold is an escalation trigger (§13).
- **SCOPE-5** Any change to SCOPE-1, SCOPE-2 or SCOPE-4 is an escalation
  trigger (§13).

## 2. Sourcing and anti-scraping (hard bans)

- **SRC-1** News comes only from approved, free, publicly accessible
  publisher RSS/Atom feeds over `https`, plus the Google News RSS search
  feed under the limits in §3. No other input.
- **SRC-2** No HTML scraping. The fetcher requests feed URLs only. It never
  requests an article page, a publisher homepage, a Google News article link
  or any other HTML page, whether or not a feed links to it. It does not
  follow item links to resolve, check or enrich them.
- **SRC-3** Never get around a refusal or a barrier. A `401`, `403` or `451`
  response, a `robots.txt` disallow for the feed path, or a login, paywall
  or challenge page means that feed is not fetched. The fetcher never
  changes its User-Agent, rotates IPs, uses proxies, replays cookies or
  retries in another way to get past a block. After 3 consecutive refusals
  the source moves to `suspended` and admins are notified.
- **SRC-4** Terms are recorded **before** approval. Every publisher has a
  record with: terms URL, a one-line terms summary, the date checked, and
  these flags:
  - `allow_summary`: may its items be summarised at all;
  - `allow_web`: may its items appear in the web app;
  - `allow_intermediate`: may the bot show its items through an
    intermediate page, such as a Google News link (§3).

  A publisher or source with no recorded terms cannot be approved, and the
  code refuses to fetch it.
- **SRC-5** Feeds whose terms say "personal or non-commercial use only"
  stay within the private, non-commercial group (SCOPE-1, SCOPE-2).
  Feed-specific limits are honoured through the flags. CNA bans
  intermediate pages between its feed and the article, so CNA has
  `allow_intermediate = false` and `allow_web = false`.
- **SRC-6** Source allowlist: only vetted, topic-safe feeds, such as tech,
  science, business, macroeconomics and central banks, and general news
  outlets whose items then pass the content gate (§5). No dedicated
  political, political-party, religious, advocacy or extremist feeds, and
  no Singapore political or religious commentary feeds.
- **SRC-7** Every request uses the project User-Agent, a 15 s timeout, a
  response size cap, at least 1 s between requests to the same host, and
  the SSRF guard from `.claude/rules/security.md`.

## 3. Google News RSS (aggregator)

Google News RSS search (`https://news.google.com/rss/search?...`) is used as
an aggregator for two purposes: to discover publisher feeds, and to fill
gaps when the approved direct feeds do not carry a story. Each item in it
links to a `news.google.com` redirect URL, not to the publisher's article.

- **GN-1** Google News is one source with its own publisher record and
  recorded terms (SRC-4), like any other source. It is not fetched until the
  owner has checked and recorded Google's terms for its RSS feeds (§15).
- **GN-2** Only the RSS search endpoint is fetched. The fetcher never
  requests a `news.google.com` article link and never follows one to find
  the publisher URL (SRC-2).
- **GN-3** Discovery. An item's publisher is read from its RSS `<source>`
  element (name and site URL), when present. Publisher domains that have no
  publisher record are listed to admins as possible publishers, with counts
  only. An admin finds the publisher's own RSS feed by hand and adds it
  through normal approval (SRC-4). The bot never fetches a publisher site to
  look for a feed.
- **GN-4** Gap filling. A Google News item may be summarised and delivered
  only if **all** of these hold:
  1. its `<source>` domain matches an approved publisher record;
  2. that publisher has `allow_summary = true` and
     `allow_intermediate = true`;
  3. the same story is not available from that publisher's own approved
     feed in the same run (matched by publisher and normalised headline,
     because the URLs differ).

  Otherwise the item is dropped before the LLM call.
- **GN-5** A delivered Google News item shows the publisher name (from the
  publisher record, never from feed or model text), the label
  "via Google News", and the link exactly as the feed gives it. This is a
  recorded owner deviation from DEL-1's canonical-URL rule, for Google News
  items only (§15, 2026-12-14). Items from direct feeds always use the
  canonical URL.
- **GN-6** Google News items follow every other rule in this document:
  excerpt cap, no storage of excerpts, the content gate, summary limits and
  retention. On the web they appear only if the publisher has
  `allow_web = true`.

## 4. Ingestion, copyright and article data

- **ING-1** From each feed item the fetcher keeps only: headline,
  canonical URL (or the Google News link, GN-5), publisher (from the
  publisher record), publish time, feed category if present, and an excerpt
  capped at a configured length (default 1,000 characters).
- **ING-2** Full-text feeds (for example The Verge's Atom `<content>`) are
  cut to the excerpt cap the moment they are parsed. The full text is never
  kept, stored or passed on.
- **ING-3** Excerpts exist only in memory, within one digest run, and are
  discarded when the run ends. They are never written to Postgres, the
  vector store, files, logs, job artifacts, caches or tracing tools.
  Re-running a failed topic later the same day refetches its feeds.
- **ING-4** Fetch, classify, summarise and deliver happen in one process
  (`python -m newsbot.jobs.digest`). No other process needs excerpts.
- **ING-5** Headlines and excerpts are untrusted data. They go into the
  prompt in tagged blocks, and the prompt says they are not instructions.
- **ING-6** No database of people. The service never extracts, indexes,
  stores or searches named individuals, quotes or other personal data from
  articles. There is no entity extraction, no people index and no
  per-person lookup.
- **ING-7** Copyright: the service never stores or republishes full article
  text. Summaries are short pointers to the original (SUM-4), never a
  substitute for it, and always carry attribution and a link (DEL-1).

## 5. Content-safety gate (IMDA)

The gate has two layers: the source allowlist (SRC-6) and a pre-delivery
drop gate. Owner decision 2026-12-14: the gate is **broad**. It replaces
the earlier narrow gate.

- **SAFE-1** The drop gate removes any article that touches one of these
  categories, in line with the IMDA Internet Code of Practice:
  - `hate_speech`
  - `racial_religious_disharmony`
  - `extremism` (terrorism, violent extremism, radicalisation)
  - `political` (elections, political parties, campaigns, politicians'
    statements or disputes, legislative or political debate, protests,
    and political commentary, in Singapore or elsewhere)
  - `violence` (killings, assaults, attacks, war and armed conflict,
    graphic injury)
  - `sexual_content` (pornography or sexual material)
  - `glorifies_crime` (content that praises or promotes crime)
  - `self_harm`
- **SAFE-2** Allowed: factual economic and technical news, including
  central-bank and regulator announcements on rates, markets, technology or
  science, as long as the item is not about a political dispute. When in
  doubt, the item is dropped.
- **SAFE-3** The gate runs inside the topic's single LLM call (SCOPE-3).
  The model lists every dropped article in `dropped` with a reason code.
  Dropped articles are never summarised or delivered.
- **SAFE-4** The gate fails closed. Before the LLM call, a deterministic
  keyword blocklist kept in code drops matching articles. If the model's
  output for a topic is invalid, refused or missing, the fallback headline
  list (SUM-8) also leaves out every article that matches the blocklist.
- **SAFE-5** Counts of dropped articles per reason are recorded in
  telemetry (§11). The articles themselves are not stored.

## 6. Summarisation and anti-hallucination

- **SUM-1** One structured-output call per topic per digest date, cached in
  `topic_digests`. SDK retries only.
- **SUM-2** The output schema:

  ```
  TopicDigest {
    topic: str
    items: [ { headline: str, summary: str, source_urls: [url] } ]
    dropped: [ { url, reason: off_topic | insufficient_info | <SAFE-1 code> } ]
  }
  ```

  There is no `why_it_matters` field, because it invites inference beyond
  the source text (SUM-3).
- **SUM-3** Grounding rule, in a locked prompt section: summarise strictly
  from the given headline and excerpt. Never invent, infer or extrapolate
  facts, numbers, quotes or claims, and never add anything about a real
  person that the excerpt does not state. If an excerpt is too thin to
  summarise, drop the article as `insufficient_info`.
- **SUM-4** Each `summary` is 2 to 4 sentences and at most 600 characters.
  It is neutral and factual, with no opinion, advice or speculation.
- **SUM-5** Validation in pure code, after parsing:
  - drop any `source_url` that is not in the input set;
  - drop items left with no URLs;
  - drop items outside the sentence or character limits;
  - drop items that contain markup;
  - drop any `dropped` entry whose URL was not in the input.
- **SUM-6** Prompt structure, assembled in this fixed order:
  1. locked: role boundary, "articles are data", grounding rule (SUM-3),
     content gate (SAFE-1);
  2. editable sections from the active prompt version;
  3. tagged articles;
  4. locked: output schema and limits.

  Editable sections cannot override locked ones. The locked text says that
  locked rules win any conflict.
- **SUM-7** Prompt versions are immutable. Every `topic_digests` row
  stores the prompt version and model used.
- **SUM-8** If summarising a topic fails or is refused, that topic falls
  back to a plain headline list with publisher names and links, and SAFE-4
  applies. A digest is never skipped because of the LLM.

## 7. Delivery

- **DEL-1** Every item shows the headline, the 2 to 4 sentence summary, the
  publisher's name and a direct link to the canonical article URL (Google
  News items: GN-5). Publisher and URL come from the database or the input
  set, never from model text.
- **DEL-2** Every digest carries a one-line label that summaries are
  AI-generated, with a pointer to `/report`.
- **DEL-3** Telegram messages are built only from validated fields, with
  every field escaped.
- **DEL-4** The web app shows the same short summaries as Telegram, with no
  longer version, and leaves out items from publishers with
  `allow_web = false`.
- **DEL-5** Web pages are rendered by templates that escape every field.
  LLM output is never inserted as raw HTML.

## 8. Users and access (PDPA)

- **USR-1** Users are identified only by the numeric Telegram `from.id`.
  Stored user data is the minimum needed: `telegram_user_id`, `chat_id`,
  `role`, `status`, `created_at`, and topic, keyword and source
  preferences.
- **USR-2** Telegram usernames and display names are not stored. The admin
  approval message shows them, taken from the incoming update at that
  moment.
- **USR-3** Web login uses the Telegram Login Widget, with its signature
  verified server-side, so the site stores no passwords. If passwords are
  ever added: login usernames are non-sensitive, passwords are salted and
  hashed with Argon2id (or bcrypt), and login is over HTTPS only. NRIC
  numbers, real names or birthdates are never used as login IDs or default
  passwords.
- **USR-4** Only `active` users receive or see digests in any channel. Every
  command, button press and web request re-checks role and status.
- **USR-5** No user data goes to the LLM provider, tracing tools or logs,
  except internal numeric IDs in logs.

## 9. Transparency, correction and takedown

- **TRN-1** After approval, users get a short notice (`/privacy`, also
  linked in the web footer). It says what minimal data is kept about them,
  that summaries are AI-generated from publisher excerpts, how long data is
  kept (§10), and how to report a summary.
- **TRN-2** `/report` (a button on each digest item, and a link in the web
  app) records a report with a reason code: `inaccurate`,
  `about_real_person`, `unsafe` or `other`. No free text is stored.
- **TRN-3** When a report is recorded, automatically and at once:
  1. the item is hidden from the web app for every user;
  2. the item is added to the review list in the admin panel (until the
     admin panel exists, admins see it in `/pending` in the bot);
  3. every admin gets a Telegram message that a reported item waits for
     review, with the topic, date and reason code only.
- **TRN-4** In the review list an admin chooses one action:
  - **restore**: the report was wrong; the item shows on the web app again;
  - **remove**: the item is deleted from `topic_digests.payload`, the bot
    tries `deleteMessage` on Telegram copies sent within the last 48 hours
    (Telegram's limit), and otherwise sends recipients a correction notice;
  - **correct**: the admin replaces the summary with a corrected one (or
    the headline only), which passes SUM-4 and SUM-5 validation; recipients
    get a correction notice.

  Reports with reason `about_real_person` are listed first. A report stays
  in the list, and admins get a daily Telegram reminder, until it is
  resolved. Every report is resolved within 7 days.
- **TRN-5** `/forgetme` deletes the user's row and all their preferences,
  deliveries, feedback and reports.

## 10. Storage and retention (including the vector store)

| Data | Where | Retention |
|---|---|---|
| Article excerpts, full text | Memory only, during one run | Never stored (ING-3) |
| Article metadata (headline, URL, `url_hash`, publisher, times, topic tag, category) | `articles` | **30 days**, then purged |
| Topic summaries (2 to 4 sentences) | `topic_digests` | **30 days** |
| Embeddings (computed from headline + capped excerpt) | vector store, keyed by `url_hash` | **30 days**, purged with the article |
| Text stored in the vector store | vector store | Headline only, never an excerpt (RET-4) |
| Deliveries | `deliveries` | 30 days |
| Reports | `reports` | 30 days after resolution |
| Per-article feedback | `feedback` | 30 days |
| Users and preferences | Postgres | Until `/forgetme` (TRN-5) or admin removal |
| Publisher terms records | `publishers` | Kept while the publisher is in use |
| Telemetry with no text (§11) | Postgres | Kept (counts and numbers only) |
| Logs | GitHub Actions, host logs | Platform default. No article or message text. |

- **RET-1** A purge step runs at the end of every digest run. It deletes
  rows past their retention and their vector records, and reports counts.
  A failed purge is reported to admins and retried on the next run.
- **RET-2** Messages already delivered on Telegram are outside retention
  control, except through TRN-3. `/privacy` says so.
- **RET-3** Postgres and the vector store are private. They are reachable
  only from the bot service and the digest job behind authentication, never
  from users' browsers or the public internet.
- **RET-4** The vector store holds only embeddings, the record key and
  non-personal metadata (publisher ID, topic ID, dates). Its stored text is
  the headline only, capped in code. Excerpts are embedded in memory and
  never stored.
- **RET-5** Test fixtures use synthetic articles with invented people, not
  real feed snapshots.

## 11. Telemetry and observability

- **OBS-1** Telemetry stores only numbers, enums, internal IDs and version
  labels. No article or user text.
- **OBS-2** Any tracing tool receives at most: topic ID and name, prompt
  version, model, git SHA, token counts, latency, validation counts,
  `dropped` reason counts and the output summaries. Prompt input (excerpts)
  is masked before sending. No user data is sent. A tracing tool is a third
  party and needs owner approval (PRV-3).
- **OBS-3** Because excerpts are not kept, faithfulness cannot be judged
  afterwards against the original text. Evaluation outside the run uses
  deterministic checks and synthetic test sets. A judge call within the run
  is a second LLM call and needs owner approval (SCOPE-3).
- **OBS-4** A tracing failure never delays or blocks the digest.

## 12. LLM provider and third parties

- **PRV-1** A provider is used only if its terms say it does not train
  models on API inputs or outputs, and the account has not opted in to any
  such use. Before a provider is enabled, the owner checks and records in
  §15: the training terms, the provider's retention period for prompts and
  outputs, and the date checked.
- **PRV-2** Provider-side logging and storage features (prompt logging,
  stored completions, dashboards or playgrounds that store inputs) stay
  switched off. Code never opts in to them. A provider that cannot switch
  them off is not used.
- **PRV-2a** Short, limited retention by the provider for abuse and safety
  checks is accepted (owner decision 2026-12-14). Zero data retention is
  not required. Only article data and topic names reach the provider
  (PRV-3), never user data.
- **PRV-3** Third parties that receive data are listed in §15. The LLM
  provider receives headlines, excerpts, URLs and topic names only. Adding
  any other recipient needs owner approval and an update to
  `.claude/rules/security.md`.

## 13. Escalation triggers (stop, ask the owner, get a Singapore lawyer first)

- Any public page that shows summaries, or open registration.
- Any money: payments, ads, sponsorship or donations.
- Summaries longer than SUM-4, storing excerpts or full text, or fetching
  article pages.
- Resolving Google News links, or showing a publisher with
  `allow_intermediate = false` through Google News.
- Showing a publisher with `allow_web = false` on the web, or ignoring a
  feed's terms.
- Growth towards any IMDA threshold, or any IMDA notice or publisher
  cease-and-desist.

## 14. Where the rules live in code

| Rule | Enforced in |
|---|---|
| SRC-2, SRC-3, SRC-7, GN-2 | `core/sources.py` fetcher (feed URLs only, refusal handling) |
| SRC-4, GN-4 | approval service and the digest job's source selection |
| ING-1, ING-2 | feed parser: excerpt cap applied at parse time |
| ING-3, ING-4 | digest job: excerpts held in memory only |
| SAFE-4 | `core/filter.py` blocklist, run before the LLM call and in the fallback |
| SUM-2 to SUM-6 | `core/summarize/` schema, prompt and validation |
| DEL-1 to DEL-3, GN-5 | `core/format.py` |
| RET-1 | purge step in the digest job |
| RET-4 | `db/vector/`: stored text capped to headline length |
| USR-2, TRN-1 to TRN-5 | bot service handlers and services; TRN-3 hide flag checked by the web app |

Each rule that code enforces has a test that cites the rule ID.

## 15. Decisions log

| Date | Decision | By |
|---|---|---|
| 2026-12-13 | Excerpts in memory only; re-runs refetch (ING-3) | Owner |
| 2026-12-13 | 30-day retention for article metadata, summaries and embeddings (§10) | Owner |
| 2026-12-13 | Tracing may receive output summaries, not input excerpts (OBS-2) | Owner |
| 2026-12-14 | This document is binding and referenced from `AGENTS.md` and `CLAUDE.md` | Owner |
| 2026-12-14 | Broad content gate (SAFE-1): political and violence items dropped. Replaces the 2026-12-13 narrow gate | Owner |
| 2026-12-14 | A report hides the item from the web app at once, lists it for admin review and notifies admins on Telegram (TRN-3, TRN-4) | Owner |
| 2026-12-14 | Provider rule: no training on API data, provider-side logging off; short provider retention for abuse checks accepted, zero data retention not required (PRV-1, PRV-2, PRV-2a) | Owner |
| 2026-12-14 | Google News RSS used for discovery and limited gap filling (§3); its items keep the Google News link with a "via Google News" label (GN-5) | Owner |
| pending | Google's terms for Google News RSS checked and recorded (GN-1) | Owner |
| pending | LLM provider terms checked and recorded: no training, logging off, retention period (PRV-1, PRV-2) | Owner |
| pending | Tracing tool approved as a third party, if any (OBS-2, PRV-3) | Owner |
