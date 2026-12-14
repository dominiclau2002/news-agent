# news-agent

A personal Telegram news bot for one reader, the owner. It reads publisher RSS/Atom feeds, ranks the items against the owner's preferences with local models, and sends a daily digest of headlines, excerpts, authors and links exactly as the feeds give them. The owner sets preferences with buttons and free text; an LLM turns the free text into a structured JSON profile. No AI writes news text.

- Binding legal and behaviour rules: [`COMPLIANCE.md`](COMPLIANCE.md).
- Project standards for any coding agent: [`AGENTS.md`](AGENTS.md). Claude Code specifics: [`CLAUDE.md`](CLAUDE.md). Path-scoped rules and the data model: [`.claude/rules/`](.claude/rules/).
- Implementation specs: [`docs/specs/`](docs/specs/README.md). Status and acceptance criteria: GitHub issues.

## Architecture

The diagrams follow the [C4 model](https://c4model.com/): C1 shows the system and who uses it, C2 the deployable pieces and data stores, C3 the components inside them. Most components are planned; each label names the spec that builds it (`GH-n`, see [`docs/specs/`](docs/specs/README.md)), and "built" marks what exists today.

### C1: System context

```mermaid
flowchart TB
    owner["<b>Owner</b><br/><i>[Person: the only reader]</i><br/>Sets preferences with buttons and free text;<br/>reads the digest; votes on items"]
    system["<b>news-agent</b><br/><i>[Software system]</i><br/>Fetches feeds, ranks items against the profile,<br/>sends them verbatim with links"]
    telegram["<b>Telegram Bot API</b><br/><i>[External system]</i>"]
    feeds["<b>Publisher feeds</b><br/><i>[External: publisher RSS/Atom]</i>"]
    llm["<b>LLM provider</b><br/><i>[External: Anthropic by default]</i><br/>Receives free text + profile only"]
    hf["<b>Hugging Face Hub</b><br/><i>[External: pinned ranking models]</i>"]

    owner -- "Commands, buttons, free text, votes" --> telegram
    telegram -- "Webhook updates<br/>(HTTPS + secret header)" --> system
    system -- "Replies and the daily digest" --> telegram
    system -- "Fetches approved feeds" --> feeds
    system -- "One call per preference update" --> llm
    system -. "Model files, first run only" .-> hf

    classDef person fill:#08427b,stroke:#052e56,color:#fff
    classDef sys fill:#1168bd,stroke:#0b4884,color:#fff
    classDef ext fill:#999999,stroke:#6b6b6b,color:#fff
    class owner person
    class system sys
    class telegram,feeds,llm,hf ext
```

### C2: Containers

Two programs share one PostgreSQL database. The bot service handles the owner's messages and is the only place the LLM is called. The digest job fetches, ranks and sends, with no LLM.

```mermaid
flowchart TB
    owner["<b>Owner</b><br/><i>[Person]</i>"]
    telegram["<b>Telegram Bot API</b><br/><i>[External system]</i>"]

    subgraph newsagent["news-agent"]
        bot["<b>Bot service</b><br/><i>[Container: Python, FastAPI,<br/>scale-to-zero host]</i><br/>Owner check, buttons, free text,<br/>votes, /now"]
        job["<b>Digest job</b><br/><i>[Container: Python,<br/>GitHub Actions cron, once a day]</i><br/>Fetch, embed, rank, send, purge"]
        pg[("<b>PostgreSQL</b><br/><i>[Database: system of record]</i><br/>Owner, profile versions (JSONB),<br/>sources, items, votes, deliveries")]
        vec[("<b>Vector store</b><br/><i>[Qdrant embedded; pgvector planned]</i><br/>Item vectors; rebuildable from Postgres")]
    end

    feeds["<b>Publisher feeds</b><br/><i>[External]</i>"]
    llm["<b>LLM provider</b><br/><i>[External]</i>"]

    owner --> telegram
    telegram -- "Webhook (HTTPS + secret)" --> bot
    bot -- "Replies, proposed changes" --> telegram
    bot -- "Free text + profile" --> llm
    bot -- "Profile versions, sources, votes" --> pg
    job -- "Fetches approved feeds" --> feeds
    job -- "Items, deliveries; reads profile and votes" --> pg
    job -- "Indexes and searches items" --> vec
    job -- "Sends the digest" --> telegram

    classDef person fill:#08427b,stroke:#052e56,color:#fff
    classDef container fill:#438dd5,stroke:#2e6295,color:#fff
    classDef ext fill:#999999,stroke:#6b6b6b,color:#fff
    class owner person
    class bot,job,pg,vec container
    class telegram,feeds,llm ext
```

### C3: Components

Orange is the only AI text call. Green is where the owner's choices are applied.

```mermaid
flowchart TB
    telegram["<b>Telegram Bot API</b><br/><i>[External]</i>"]

    subgraph botsvc["Bot service: src/newsbot/bot/ + services"]
        webhook["<b>Webhook endpoint</b><br/><i>bot/app.py</i><br/>Secret check, owner check,<br/>always 200 (built + GH-4)"]
        handlers["<b>Handlers</b><br/>/start /topics /sources /profile<br/>/now /privacy /forgetme, free text,<br/>votes (GH-4 to GH-6)"]
        parser["<b>Preference parser</b><br/><i>core/preferences/</i><br/>Free text to PreferenceProfile JSON,<br/>validated, owner confirms (GH-2)"]
    end

    subgraph digest["Digest job: python -m newsbot.jobs.digest"]
        fetcher["<b>Fetcher and parser</b><br/><i>core/sources.py</i><br/>Feed URLs only, refusal handling,<br/>excerpt cut to 500 chars (GH-1)"]
        vector["<b>Hybrid search</b><br/><i>db/vector/</i><br/>Dense + BM25 + cross-encoder,<br/>local models (built, GH-8)"]
        ranker["<b>Filter and ranker</b><br/><i>core/filter.py, core/rank.py</i><br/>Muted, excluded, blocklist; rerank;<br/>vote adjustment; dedupe (GH-3)"]
        formatter["<b>Formatter and sender</b><br/><i>core/format.py, core/telegram.py</i><br/>Verbatim fields, escaped, link to<br/>publisher, vote buttons (GH-3)"]
    end

    pg[("<b>PostgreSQL</b>")]
    feeds["<b>Publisher feeds</b><br/><i>[External]</i>"]
    llm["<b>LLM provider</b><br/><i>[External]</i>"]

    telegram -- "Updates" --> webhook --> handlers
    handlers -- "Free text" --> parser
    parser -- "Free text + profile" --> llm
    handlers -- "Confirmed profile, votes" --> pg
    fetcher -- "Fetch" --> feeds
    fetcher -- "Items" --> pg
    fetcher -- "Embed and index" --> vector
    pg -- "Profile, votes, items" --> ranker
    vector --> ranker --> formatter
    formatter -- "sendMessage" --> telegram

    classDef comp fill:#85bbf0,stroke:#5d82a8,color:#000
    classDef ai fill:#f5a623,stroke:#b87a17,color:#000
    classDef custom fill:#7ed321,stroke:#5a9a17,color:#000
    classDef store fill:#438dd5,stroke:#2e6295,color:#fff
    classDef ext fill:#999999,stroke:#6b6b6b,color:#fff
    class webhook,handlers,fetcher,formatter,vector comp
    class parser ai
    class ranker custom
    class pg store
    class telegram,feeds,llm ext
```

### Where things happen

| Concern | Where | Notes |
| :---- | :---- | :---- |
| Data storage | PostgreSQL (all records); Qdrant embedded (item vectors) | Postgres is the system of record. Items and vectors are purged after 30 days. |
| AI text call | Preference parser in the bot service | One call per free-text preference update. Never in the digest path; never sees feed content. |
| Ranking | Digest job, local models | Embeddings, BM25 and the cross-encoder only score items. |
| News text | Feeds, shown verbatim | Headline, excerpt (at most 500 characters), author, publisher, date and link. |

### What the owner can customise

| What | How | Stored in | Applied by |
| :---- | :---- | :---- | :---- |
| Anything in words ("less crypto, more chip industry news") | Free text message, then Confirm | `preferences.profile` (JSONB) | Ranker and filter |
| Topics and their weight | `/topics` buttons | `preferences.profile` | Ranker |
| Muted / preferred sources and authors | `/sources` buttons, or free text | `preferences.profile` | Filter and ranker |
| Item feedback | Thumbs buttons on each item | `feedback` | Ranker (similar items move up or down) |
| Feeds | Owner adds them with their terms recorded | `sources` | Fetcher reads approved feeds only |
| LLM provider and model | `LLM_PROVIDER`, `LLM_MODEL` | Environment | Preference parser |
| Send time | Cron in `.github/workflows/digest.yml` | Repository | One daily run |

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
| `ADMIN_TELEGRAM_IDS` | no | bot, job | Numeric Telegram user ID of the owner. To be renamed `OWNER_TELEGRAM_ID` with a single value in GH-4 (SCOPE-1) |
| `DATABASE_URL` | yes | bot, job | Postgres connection string |
| `LLM_PROVIDER` | no | bot | `anthropic` (default), `openai` or `gemini` |
| `LLM_MODEL` | no | bot | Default `claude-opus-5-5` |
| `ANTHROPIC_API_KEY` | yes | bot | When `LLM_PROVIDER=anthropic` |
| `OPENAI_API_KEY` | yes | bot | When `LLM_PROVIDER=openai` |
| `GEMINI_API_KEY` | yes | bot | When `LLM_PROVIDER=gemini` |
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

`text` (headline + excerpt) is embedded. The store keeps only `headline`, capped at `MAX_STORED_TEXT_CHARS`; Postgres holds the excerpt.

## Compliance

A personal tool for one reader: free, private, publisher feeds only, and no AI-written news. [`COMPLIANCE.md`](COMPLIANCE.md) is binding and lists the escalation triggers (a second reader, public pages, money, AI-written news text, page fetching). It is not legal advice.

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
