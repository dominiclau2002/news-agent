# news-agent: Compliance and Behaviour Specification

**Status: BINDING.** Rewritten by the owner's decision on 2026-12-14 for the
personal-use scope in §1. It replaces every earlier version. It is
referenced from `AGENTS.md` and `CLAUDE.md` as a critical standard.

- Where this document and another project document disagree, the
  **stricter** rule applies, and the conflict is flagged to the owner.
- A request to break a rule here is a deviation request (see `AGENTS.md`):
  name the rule ID, ask the owner to confirm, and never proceed silently.
- Agents never edit this file on their own initiative (see the file
  integrity rule in `CLAUDE.md`). Changes come from the owner.

This document is based on general research checked on 2026-12-14. It is
**not legal advice**. Every item in §11 needs a Singapore lawyer's opinion
before it happens.

Each rule has an ID, so issues, PRs, code comments and tests can cite it.

## 1. Operating model (the facts this document rests on)

1. **One reader.** The only person who uses the bot and receives its output
   is the owner. Nobody else gets digests, search results or a login.
2. **Free and private.** No money changes hands, and nothing is published.
3. **Publisher feeds only.** News comes from RSS/Atom feeds that publishers
   provide. Nothing else is fetched.
4. **No AI-written news.** The bot shows each item's headline, excerpt,
   author and link exactly as the publisher's feed gives them. No AI writes,
   summarises, translates or paraphrases news text.
5. **The LLM only reads the owner's own words.** It turns the owner's free
   text into a structured preference profile. It never receives feed
   content.
6. **Local models rank.** Embedding, BM25 and cross-encoder models run on
   our own infrastructure. They score items; they never produce text.

If any of these facts changes, this assessment no longer holds. See §11.

## 2. Legal assessment

| Law or duty | Assessment for the model in §1 | What we still do |
|---|---|---|
| PDPA 2012 | Section 4(1) puts no obligations on an individual acting in a personal or domestic capacity. A personal reading tool fits this (inference). | Keep user data minimal, give the owner a privacy notice and a delete command anyway (§8). |
| IMDA Internet Code of Practice (Broadcasting Act) | It binds Internet Service Providers and Internet Content Providers under the class licence, for content made available to the public. A private tool with one reader does not make content available to the public (inference). | Keep the content filter as a personal preference (§7). No public pages (SCOPE-3). |
| Copyright Act 2021 | Reading publisher feeds in a private reader is the use feeds are made for. Showing the publisher's own headline and short excerpt to the owner, with a link back, is low risk. AI rewriting was the main risk, and it is gone (ART-2). | Cap excerpts, never store or show full text, always link to the publisher (§5). |
| Feed terms (contract) | Many feeds allow "personal" or "non-commercial" use. One private reader fits that. | Record each feed's terms before use and drop feeds whose terms forbid automated reading (SRC-4). |
| Computer Misuse Act | Getting around an access control is the real legal line, whatever the audience. | Never get around a refusal, login, paywall or block (SRC-3). |
| LLM provider terms | The provider receives only the owner's preference text. | No training on API data, provider-side logging off (AI-4). |

## 3. Scope

- **SCOPE-1** Owner only. The bot serves exactly one Telegram account, set
  by `OWNER_TELEGRAM_ID`. Updates from any other account are dropped
  without a reply and without storing anything about the sender.
- **SCOPE-2** Free and non-commercial: no subscriptions, fees, ads,
  donations, sponsorship or affiliate links.
- **SCOPE-3** No public pages. Any web view is behind a login that only the
  owner can pass.

## 4. Sourcing and fetching

- **SRC-1** News comes only from RSS/Atom feeds over `https` that the
  publisher itself provides.
- **SRC-2** The fetcher requests feed URLs only. It never requests an
  article page, a publisher homepage or any other HTML page, and it never
  follows item links to resolve, check or enrich them.
- **SRC-3** Never get around a refusal or a barrier. A `401`, `403` or `451`
  response, a `robots.txt` disallow for the feed path, or a login, paywall
  or challenge response stops that feed. The fetcher never changes its
  User-Agent, rotates IPs, uses proxies or replays cookies to get past a
  block. After 3 refusals in a row the source is `suspended` and the owner
  is told.
- **SRC-4** Before a feed is used, its source record holds the terms URL,
  a one-line terms summary and the date checked. A feed whose terms forbid
  automated reading, or forbid personal-reader use, is not added.
- **SRC-5** Polite fetching: the project User-Agent, a 15 s timeout, a
  response size cap, at least 1 s between requests to the same host, and
  the SSRF guard in `.claude/rules/security.md`.
- **AGG-1** No aggregators: no Google News, news search feeds, news APIs,
  or feeds built by third parties from scraped pages. Owner decision
  2026-12-14: Google News terms limit use to "your own personal use" and
  its links are redirects, not publisher URLs.

## 5. Article data and display

- **ART-1** From each feed item the fetcher keeps only: headline, excerpt,
  author (as the feed gives it), publisher (from the source record), item
  link, publish time and fetch time.
- **ART-2** Verbatim only. No AI, local or remote, writes, summarises,
  translates or paraphrases a headline or excerpt, anywhere in the system.
  Only these mechanical changes are allowed: HTML stripped to plain text,
  whitespace normalised, and the excerpt cut (ART-3).
- **ART-3** The excerpt is the feed's own `description` or `summary`, cut
  at a word boundary to at most 500 characters, with "…" added when cut.
  Full-text content (for example an Atom `<content>` body) is never stored:
  if a feed has no summary, the excerpt is the first 500 characters of the
  content, cut the same way, and the rest is discarded at parse time.
- **ART-4** Every displayed item shows: headline, excerpt, author (when the
  feed gives one), publisher name, publish date, and a link to the item's
  own URL at the publisher. The link never points to a page we host or to
  any intermediate page.
- **ART-5** Feed text is untrusted. Every field is escaped before display,
  and publisher HTML is never passed through as markup.
- **ART-6** Authors are attribution. The owner may prefer or mute an
  author by the exact name in the feed's author field. Nothing extracts,
  stores or indexes people named inside headlines or excerpts.

## 6. AI use

- **AI-1** The LLM has one job: turn the owner's free text, plus the
  current profile and the lists of available sources and topics, into a
  new preference profile in a fixed JSON schema.
- **AI-2** The LLM never receives feed content: no headlines, excerpts,
  authors or links. It is never called while building or sending a digest,
  so a digest never depends on it.
- **AI-3** Output is untrusted. It is validated against the schema
  (known fields only, length and count limits, source IDs that exist), and
  the owner sees a plain-text summary of the change and confirms it before
  it is saved. Invalid output changes nothing.
- **AI-4** A provider is used only if its terms say it does not train on
  API data and its provider-side logging or stored-completion features are
  off. Short retention for abuse checks is accepted. The owner records the
  check (§12). The provider receives the free text and the profile, never
  Telegram IDs.
- **AI-5** One LLM call per preference update. No retries beyond the SDK's
  own, no per-item or per-digest calls, no fallback models without owner
  approval.
- **AI-6** Local ranking models (embedding, BM25, cross-encoder) run on our
  own infrastructure, send nothing to third parties, and only produce
  scores.

## 7. Content filter (personal preference)

- **FLT-1** The filter is a preference, not a legal requirement under §1.
  It drops items that match the profile's excluded topics or keywords, plus
  a default blocklist kept in code (graphic violence, sexual content, hate
  speech, extremism), which the owner can switch off.
- **FLT-2** The filter is deterministic and runs on stored text before
  ranking. It uses no LLM (AI-2).
- **FLT-3** Dropped items are counted per reason in the run log. Their text
  is not logged.

## 8. Owner data

- **OWN-1** Stored about the owner: Telegram user ID, chat ID, the current
  preference profile (JSONB), the last 20 profile versions with the free
  text that produced each, and thumbs votes.
- **OWN-2** `/privacy` shows what is stored, which provider receives the
  free text, and how long data is kept. Sent once at `/start`.
- **OWN-3** `/profile` shows the current profile in plain text. `/forgetme`
  deletes every row about the owner, including profile history and votes.
- **OWN-4** Logs hold IDs, counts, stage names and exception class names,
  never free text, profile content or feed text.

## 9. Security

- **SEC-1** Every webhook request is checked against
  `TELEGRAM_WEBHOOK_SECRET` with a constant-time compare before anything
  else runs. SCOPE-1 is checked next.
- **SEC-2** Postgres and the vector store are private, reachable only from
  the bot service and the digest job.
- **SEC-3** Secrets live only in `.env`, GitHub Actions secrets or the
  host's secret manager, and are read as `SecretStr`.

## 10. Retention

| Data | Where | Retention |
|---|---|---|
| Items (ART-1 fields, excerpt capped by ART-3) | `items` | 30 days, then purged |
| Vectors for those items | vector store | Purged with the item |
| Deliveries (which items were sent) | `deliveries` | 30 days |
| Thumbs votes | `feedback` | 180 days (they shape ranking) |
| Profile and its last 20 versions | `preferences` | Until `/forgetme` |
| Run counts (no text) | `job_runs` | Kept |

- **RET-1** A purge step runs at the end of every digest run and reports
  counts. A failed purge is reported to the owner and retried next run.

## 11. Escalation triggers (stop, ask the owner, get a Singapore lawyer first)

- Any second person who receives output, gets a login or uses the bot.
- Any public page, open sign-up or sharing feature.
- Any money: payments, ads, sponsorship, donations or affiliate links.
- Any AI-generated text about news content (summaries, rewrites,
  translations).
- Fetching article pages, or storing or showing full article text.
- Adding an aggregator or a news API.

## 12. Where the rules live in code

| Rule | Enforced in |
|---|---|
| SRC-1 to SRC-5, AGG-1 | `core/sources.py` fetcher and the source service |
| ART-1 to ART-3 | feed parser |
| ART-4, ART-5 | `core/format.py` |
| AI-1 to AI-5 | `core/preferences/` parser, schema and validation |
| FLT-1 to FLT-3 | `core/filter.py` |
| SCOPE-1, SEC-1 | webhook route, before dispatch |
| OWN-2, OWN-3 | bot handlers and the preference service |
| RET-1 | purge step in the digest job |

Each rule that code enforces has a test that cites the rule ID.

## 13. Decisions log

| Date | Decision | By |
|---|---|---|
| 2026-12-14 | Scope changed to one reader (the owner). No AI-written news; the LLM only parses the owner's preferences. This document was rewritten from scratch for that scope, and earlier rules for a group service (summaries, broad IMDA gate, publisher web flags, excerpts in memory only) are retired | Owner |
| 2026-12-14 | Google News and all aggregators removed (AGG-1) | Owner |
| 2026-12-14 | Content filter kept as a personal preference (FLT-1) | Owner |
| 2026-12-14 | Privacy notice and delete command kept "just in case" (OWN-2, OWN-3) | Owner |
| 2026-12-14 | Per-update LLM calls for preference parsing approved (AI-5) | Owner |
| pending | LLM provider terms checked and recorded: no training, logging off (AI-4) | Owner |
