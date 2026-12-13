# Scaffold — repository, standards and security tooling

There is no GitHub issue for this work; it created the repository the issues
will live in. This spec records what the scaffold contains and how it was
checked.

## Contents

- Agent standards: `AGENTS.md` (human-owned), `CLAUDE.md` (imports
  `AGENTS.md`, Claude Code mechanics), `.claude/lessons.md`,
  `.claude/rules/{python,telegram-bot,llm,database,ci,security}.md`.
- Tooling: uv with `uv.lock` and `.python-version` (3.13), Ruff, pytest with
  pytest-cov, Bandit, pip-audit, pre-commit (gitleaks, private-key check,
  `.env` refusal, uv lock check, Ruff).
- Secrets: `.env` (gitignored, empty placeholders), `.env.example`
  (committed, names only), `SECURITY.md`, `.gitleaks.toml` with a Telegram
  token rule.
- GitHub: `ci.yml` (lint, test, coverage, audit), `security-scan.yml`
  (Semgrep, Bandit, pip-audit, gitleaks), `digest.yml` (manual only until
  GH-3), Dependabot (uv, Actions, Docker), `CODEOWNERS`, PR and issue
  templates. Actions pinned to commit SHAs; least-privilege permissions.
- Code: `config.py` (settings with `SecretStr`), `security.py` (webhook
  secret check, log redaction), `bot/app.py` (`/healthz`, webhook secret
  check, API docs disabled), `jobs/digest.py` (refuses to run until GH-3).
- `Dockerfile`: uv from a pinned image, locked install without dev tools,
  non-root user, no secrets.

## Verification

- `uv sync --locked` succeeds on Python 3.13.
- `uv run ruff check .` and `uv run ruff format --check .` pass.
- `uv run pytest` passes with no network access and no `.env`, with
  coverage reported.
- `uv run bandit -r src -ll` finds nothing.
- `pip-audit` against `uv export` of the lockfile finds no known
  vulnerabilities.
- `git check-ignore .env` confirms `.env` is ignored and `.env.example` is
  not.
- Semgrep and gitleaks run in CI on the first push (not installed locally).
