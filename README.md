# news-agent

A Telegram bot that sends each approved user a daily news digest on the topics they choose. Users pick topics and suggest feeds from the bot, an admin approves users and sources, and an LLM summarises each topic once a day.

- Project standards for any coding agent: [`AGENTS.md`](AGENTS.md). Claude Code specifics: [`CLAUDE.md`](CLAUDE.md). Path-scoped rules and the data model: [`.claude/rules/`](.claude/rules/).
- Implementation specs: [`docs/specs/`](docs/specs/README.md). Status and acceptance criteria: GitHub issues.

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
        Document(key="1", text="Chipmaker unveils new AI accelerator", metadata={"topic": "ai"}),
        Document(key="2", text="Central bank holds interest rates", metadata={"topic": "economy"}),
    ]
)
for match in searcher.search("semiconductors for machine learning", limit=5):
    print(round(match.score, 3), match.text)
```

Embedded mode locks the folder to one process at a time.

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
