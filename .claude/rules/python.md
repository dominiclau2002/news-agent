---
paths:
  - "src/**/*.py"
  - "tests/**/*.py"
---

- Python 3.13. uv only (`uv add`, `uv add --dev`, `uv remove`), never
  `pip install`. `uv.lock` is committed and must stay in sync; CI runs
  `uv sync --locked` and fails if it isn't.
- Run everything through uv: `uv run pytest`, `uv run ruff check .`,
  `uv run ruff format .`.
- Ruff is both linter and formatter (line length 100). Do not add Black or
  another formatter.
- Type hints on every public function. Prefer `X | None` over
  `Optional[X]`.
- Configuration comes from `newsbot.config.get_settings()`. Do not read
  `os.environ` elsewhere.
- Pure logic in `src/newsbot/core/` must not import FastAPI or database
  drivers. LLM SDKs are imported only by the provider adapters in
  `core/preferences/`; vector database clients and
  embedding libraries only by `db/vector/` adapters.
- Route handlers stay thin — they verify, parse, call one service function
  and answer.
- pytest with pytest-cov. Tests never touch the network, a real database,
  a real LLM or a real Telegram bot; `tests/conftest.py` clears secret env
  vars and runs each test outside the repo so `.env` is never read.
- Test data uses obviously fake IDs and tokens, never real ones.
