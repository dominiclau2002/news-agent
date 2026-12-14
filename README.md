# news-agent

A Telegram bot that sends each approved user a daily news digest on the topics they choose. Users pick topics and suggest feeds from the bot, an admin approves users and sources, and an LLM summarises each topic once a day.

- Project standards for any coding agent: [`AGENTS.md`](AGENTS.md). Claude Code specifics: [`CLAUDE.md`](CLAUDE.md). Path-scoped rules and the data model: [`.claude/rules/`](.claude/rules/).
- Implementation specs: [`docs/specs/`](docs/specs/README.md). Status and acceptance criteria: GitHub issues.

## Architecture

The diagrams follow the [C4 model](https://c4model.com/): C1 shows the system and who uses it, C2 the deployable pieces and data stores, C3 the components inside them. Most components are planned; each label names the spec that builds it (`GH-n`, see [`docs/specs/`](docs/specs/README.md)), and "built" marks what exists today.

### C1: System context

Who uses news-agent and which outside systems it depends on.

```mermaid
flowchart TB
    reader["<b>Reader</b><br/><i>[Person: approved Telegram user]</i><br/>Picks topics, keywords and sources;<br/>reads the daily digest"]
    admin["<b>Admin</b><br/><i>[Person: owner]</i><br/>Approves users and feeds;<br/>chooses the LLM, prompt and send time"]
    system["<b>news-agent</b><br/><i>[Software system]</i><br/>Fetches news, summarises each topic once a day<br/>and sends every user a personalised digest"]
    telegram["<b>Telegram Bot API</b><br/><i>[External system]</i>"]
    feeds["<b>News feeds</b><br/><i>[External: RSS/Atom, Google News RSS]</i>"]
    llm["<b>LLM provider</b><br/><i>[External: Anthropic by default; OpenAI,<br/>Gemini or OpenAI-compatible]</i>"]
    hf["<b>Hugging Face Hub</b><br/><i>[External: pinned embedding models]</i>"]

    reader -- "Commands and buttons" --> telegram
    admin -- "Approve / reject" --> telegram
    telegram -- "Webhook updates<br/>(HTTPS + secret header)" --> system
    system -- "Replies and the daily digest" --> telegram
    system -- "Fetches approved feeds" --> feeds
    system -- "One summary call per topic per day" --> llm
    system -. "Model files, first run only" .-> hf

    classDef person fill:#08427b,stroke:#052e56,color:#fff
    classDef sys fill:#1168bd,stroke:#0b4884,color:#fff
    classDef ext fill:#999999,stroke:#6b6b6b,color:#fff
    class reader,admin person
    class system sys
    class telegram,feeds,llm,hf ext
```

### C2: Containers

Two programs share one PostgreSQL database. The bot service only answers people; the digest job does the daily work, including the only LLM call.

```mermaid
flowchart TB
    reader["<b>Reader / Admin</b><br/><i>[Person]</i>"]
    telegram["<b>Telegram Bot API</b><br/><i>[External system]</i>"]

    subgraph newsagent["news-agent"]
        bot["<b>Bot service</b><br/><i>[Container: Python, FastAPI,<br/>scale-to-zero host]</i><br/>Commands, buttons, approvals,<br/>preferences, /now"]
        job["<b>Digest job</b><br/><i>[Container: Python,<br/>GitHub Actions cron, once a day]</i><br/>Fetch, summarise, personalise, send"]
        pg[("<b>PostgreSQL</b><br/><i>[Database: system of record]</i><br/>Users, topics, keywords, sources,<br/>mute/prefer, articles, cached<br/>topic digests, deliveries, feedback")]
        vec[("<b>Vector store</b><br/><i>[Qdrant embedded, local folder;<br/>pgvector planned]</i><br/>Article vectors for hybrid<br/>search; rebuildable from Postgres")]
    end

    feeds["<b>News feeds</b><br/><i>[External: RSS/Atom]</i>"]
    llm["<b>LLM provider</b><br/><i>[External]</i>"]
    hf["<b>Hugging Face Hub</b><br/><i>[External]</i>"]

    reader -- "Commands, buttons" --> telegram
    telegram -- "Webhook (HTTPS + secret)" --> bot
    bot -- "Replies, approval requests, /now digest" --> telegram
    bot -- "Reads/writes users, preferences,<br/>sources; reads cached digests" --> pg
    job -- "Stores articles, cached digests,<br/>deliveries; reads preferences" --> pg
    job -- "Indexes and searches articles" --> vec
    job -- "Fetches approved feeds" --> feeds
    job -- "One call per topic per day" --> llm
    job -. "Pinned models, first run" .-> hf
    job -- "Sends each user's digest" --> telegram

    classDef person fill:#08427b,stroke:#052e56,color:#fff
    classDef container fill:#438dd5,stroke:#2e6295,color:#fff
    classDef store fill:#438dd5,stroke:#2e6295,color:#fff
    classDef ext fill:#999999,stroke:#6b6b6b,color:#fff
    class reader person
    class bot,job container
    class pg,vec store
    class telegram,feeds,llm,hf ext
```

### C3: Components

Where the logic sits. Orange is the AI call; green is where each user's choices are applied.

```mermaid
flowchart TB
    telegram["<b>Telegram Bot API</b><br/><i>[External]</i>"]

    subgraph botsvc["Bot service: src/newsbot/bot/ + services"]
        webhook["<b>Webhook endpoint</b><br/><i>bot/app.py</i><br/>Secret check first, drop repeated<br/>update_id, always 200 (built + GH-4)"]
        handlers["<b>Command and button handlers</b><br/><i>bot/</i><br/>/start /topics /addtopic /suggest<br/>/sources /pending /now (GH-4 to GH-7)"]
        services["<b>Services</b><br/>users and approvals, topics and keywords,<br/>source moderation + SSRF guard, mute/prefer,<br/>feedback; re-check role and status on every press"]
    end

    subgraph digest["Digest job: python -m newsbot.jobs.digest"]
        fetcher["<b>Fetcher</b><br/><i>core/sources.py, core/filter.py</i><br/>Approved feeds only, normalise URLs,<br/>dedupe by url_hash, last 26 h (GH-1)"]
        vector["<b>Hybrid search</b><br/><i>db/vector/</i><br/>Dense + BM25 + rerank, local pinned<br/>FastEmbed models (built, GH-8)"]
        summarizer["<b>Summariser: the only AI call</b><br/><i>core/summarize/</i><br/>Versioned prompt, provider adapter,<br/>schema validation, drop unknown URLs,<br/>headline fallback (GH-2)"]
        assembler["<b>Personaliser</b><br/><i>per user, no LLM</i><br/>Chosen topics, include/exclude keywords,<br/>drop muted sources, preferred first,<br/>feedback ranking (GH-5 to GH-7)"]
        formatter["<b>Formatter</b><br/><i>core/format.py</i><br/>Escaped HTML, split under 4,096<br/>characters (GH-3)"]
        sender["<b>Sender</b><br/><i>core/telegram.py</i><br/>retry_after, one delivery per<br/>user per day (GH-3, GH-6)"]
    end

    db["<b>Data access</b><br/><i>db/</i><br/>Parameterised SQL"]
    pg[("<b>PostgreSQL</b>")]
    qd[("<b>Qdrant (embedded)</b>")]
    feeds["<b>News feeds</b><br/><i>[External]</i>"]
    llm["<b>LLM provider</b><br/><i>[External]</i>"]

    telegram -- "Updates" --> webhook
    webhook --> handlers --> services
    services --> db
    services -- "Replies, /now digest" --> telegram

    fetcher -- "Fetch" --> feeds
    fetcher -- "New articles" --> db
    fetcher -. "Index articles" .-> vector
    vector --> qd
    db -- "Today's articles per topic" --> summarizer
    summarizer -- "One call per topic per day" --> llm
    summarizer -- "Cache in topic_digests" --> db
    db -- "Cached digests + each user's preferences" --> assembler
    assembler --> formatter --> sender
    sender -- "sendMessage" --> telegram
    sender -- "Record delivery" --> db
    db --> pg

    classDef comp fill:#85bbf0,stroke:#5d82a8,color:#000
    classDef ai fill:#f5a623,stroke:#b87a17,color:#000
    classDef custom fill:#7ed321,stroke:#5a9a17,color:#000
    classDef store fill:#438dd5,stroke:#2e6295,color:#fff
    classDef ext fill:#999999,stroke:#6b6b6b,color:#fff
    class webhook,handlers,fetcher,formatter,sender,db,vector comp
    class summarizer ai
    class services,assembler custom
    class pg,qd store
    class telegram,feeds,llm ext
```

### Where things happen

| Concern | Where | Notes |
| :---- | :---- | :---- |
| Data storage | PostgreSQL (all records); Qdrant embedded (article vectors, digest job only) | Postgres is the system of record. The vector store can be rebuilt from it; pgvector is the planned production store. |
| Business logic | Services (bot) and `core/` (digest job) | Route handlers stay thin. `core/` is pure logic apart from the provider adapters. |
| AI invocation | Summariser in the digest job (`core/summarize/`) | One call per topic per day, cached in `topic_digests` and shared by every user who follows that topic. Embedding models run locally and are not LLM calls. |
| End-user usage | Telegram commands and buttons, handled by the bot service | `/start` to register, then topic, keyword and source choices; the digest arrives once a day, or on demand with `/now`. |

### What can be customised

The AI summary of a topic is the same for everyone who follows it, so cost does not grow with users. Personalisation happens after summarising, in code, with no further LLM calls.

| What | Who | How | Stored in | Applied by |
| :---- | :---- | :---- | :---- | :---- |
| Topics followed | Reader | `/topics`, `/addtopic` | `topics`, `user_topics` | Personaliser picks those topics' cached digests |
| Include / exclude keywords | Reader | Per topic; the command is not specified yet | `user_topics.include_kw`, `exclude_kw` | Personaliser keeps or drops summary items |
| Muted / preferred sources | Reader | `/sources` | `user_sources` | Personaliser drops muted links, lists preferred first |
| New feeds | Reader suggests, admin approves | `/suggest`, `/pending` | `sources.status` | Fetcher reads approved feeds only |
| Feedback | Reader | 👍/👎 buttons | `feedback` | Optional ranking within a topic (GH-7) |
| AI provider and model | Owner | `LLM_PROVIDER`, `LLM_MODEL` | Environment | Summariser adapter |
| AI prompt and output shape | Owner | `core/summarize/prompts/topic_digest_vN.md`, `PROMPT_VERSION`, the `TopicDigest` schema | Repository | Summariser; output is validated and turned into escaped HTML by the formatter |
| Send time | Owner | Cron in `.github/workflows/digest.yml` | Repository | One daily run for every user |

## Local setup

Dependencies are managed with [uv](https://docs.astral.sh/uv/) only; never `pip install`. `uv.lock` pins every version and is committed with any dependency change.

```bash
uv sync                     # creates .venv with Python 3.13, the dev and vector groups
cp .env.example .env        # then fill in values; .env is gitignored
uv run pre-commit install   # secret scanning, lockfile check and lint on every commit
```

Add or remove dependencies with `uv add <pkg>`, `uv add --dev <pkg>` and `uv remove <pkg>`.

## Checks

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest                # includes the coverage report
uv run bandit -r src -ll
uv export --locked --format requirements-txt --no-emit-project -o /tmp/req.txt && uv run pip-audit -r /tmp/req.txt --disable-pip
```

## Run the bot service locally

```bash
uv run uvicorn newsbot.bot.app:app --reload
```

## Configuration

All configuration comes from environment variables: `.env` locally, GitHub Actions secrets and variables in CI, the host's secret manager in production. `.env.example` lists every name.

| Name | Secret | Used by | Value |
| :---- | :---- | :---- | :---- |
| `TELEGRAM_BOT_TOKEN` | yes | bot, job | From @BotFather |
| `TELEGRAM_WEBHOOK_SECRET` | yes | bot | Random 32+ characters; Telegram sends it in `X-Telegram-Bot-Api-Secret-Token` |
| `ADMIN_TELEGRAM_IDS` | no | bot, job | Comma-separated numeric Telegram user IDs |
| `DATABASE_URL` | yes | bot, job | Postgres connection string |
| `LLM_PROVIDER` | no | job | `anthropic` (default), `openai` or `gemini` |
| `LLM_MODEL` | no | job | Default `claude-opus-5-5` |
| `ANTHROPIC_API_KEY` | yes | job | When `LLM_PROVIDER=anthropic` |
| `OPENAI_API_KEY` | yes | job | When `LLM_PROVIDER=openai` |
| `GEMINI_API_KEY` | yes | job | When `LLM_PROVIDER=gemini` |
| `FEED_USER_AGENT` | no | job | `NewsAgent/0.1 (+https://github.com/dominiclau2002/news-agent)` |
| `QDRANT_PATH` | no | job | Folder for the embedded Qdrant vector store. Default `.qdrant` (gitignored) |
| `LOG_LEVEL` | no | bot, job | Default `INFO` |

## Vector store (experimental, GH-8)

`src/newsbot/db/vector/` defines a `VectorStore` interface with hybrid search: dense vectors plus BM25, fused with reciprocal rank fusion, then optionally reranked by a cross-encoder. The first implementation is Qdrant in embedded local mode (no server); pgvector is planned for production. The `vector` dependency group (`qdrant-client`, `fastembed`, both pinned) is installed by `uv sync` and in CI, but not in the bot's Docker image.

Try it locally. The three FastEmbed models download once from Hugging Face on first use, then run on your machine. Each is pinned to a commit, and its weight files are checked against SHA-256 hashes before loading (see `fastembed_models.py`):

```python
from newsbot.db.vector import Document, HybridSearcher
from newsbot.db.vector.fastembed_models import FastEmbedBM25, FastEmbedDense, FastEmbedReranker
from newsbot.db.vector.qdrant import open_qdrant_store

dense = FastEmbedDense()
store = open_qdrant_store(".qdrant", "articles", dense.dimensions)
searcher = HybridSearcher(store, dense, FastEmbedBM25(), FastEmbedReranker())
searcher.index(
    [
        Document(
            key="1",
            text="Chipmaker unveils new AI accelerator. The chip targets data centres.",
            headline="Chipmaker unveils new AI accelerator",
            metadata={"topic": "ai"},
        ),
        Document(
            key="2",
            text="Central bank holds interest rates. Inflation eased last quarter.",
            headline="Central bank holds interest rates",
            metadata={"topic": "economy"},
        ),
    ]
)
for match in searcher.search("semiconductors for machine learning", limit=5):
    print(round(match.score, 3), match.text)
```

Embedded mode locks the folder to one process at a time.

`text` is embedded in memory only. The store keeps `headline`, capped at `MAX_STORED_TEXT_CHARS`, so excerpts never reach disk (`COMPLIANCE.md` ING-3, RET-4).

## Compliance

The service is private, invite-only, free and non-commercial, and follows Singapore law. [`COMPLIANCE.md`](COMPLIANCE.md) is binding: feeds only (no scraping), terms recorded before a feed is approved, excerpts in memory only, 2 to 4 sentence summaries with publisher name and link, a content gate that fails closed, and 30-day retention. It is not legal advice.

## Security scanning

Every pull request to `main`, and every push to it, runs `.github/workflows/security-scan.yml`:

| Job | What it checks |
| :---- | :---- |
| `semgrep` | Semgrep Community Edition with `p/security-audit` and `p/owasp-top-ten`; fails on ERROR findings |
| `python-sast` | Bandit over `src/` (medium severity and up), then pip-audit over the locked dependencies |
| `gitleaks` | Secrets anywhere in the git history |

`ci.yml` runs lint, format and tests with coverage. Dependabot opens weekly PRs for uv packages, GitHub Actions and the Docker base images. Pre-commit runs gitleaks, a private-key check, a `.env` refusal, the uv lock check and Ruff before each commit.

GitHub CodeQL is not used: code scanning on private repositories needs a paid plan, so Semgrep and Bandit cover static analysis instead. Turn on secret scanning with push protection, Dependabot alerts and branch protection for `main` in the repository settings (see [`SECURITY.md`](SECURITY.md)).

## Licence

MIT, see [`LICENSE`](LICENSE).
