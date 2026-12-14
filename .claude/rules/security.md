# Security and data handling

## Baseline rules

- Never commit secrets, API keys, bot tokens, connection strings, or
  `.env` contents. Secrets come only from `.env` (local, gitignored),
  GitHub Actions secrets, or the host's secret manager.
- Never commit real Telegram user IDs, chat IDs, usernames, message text
  or user preferences — including into tests, fixtures, sample data,
  docstrings, logs or commit messages. Use obviously fake values such as
  `123456789`.
- Settings load secrets as `SecretStr`. Read them with
  `.get_secret_value()` only at the point of use; never pass the raw value
  into a log call, exception message or response.
- All logging goes through `newsbot.security.configure_logging`, whose
  filter redacts bot tokens, API keys and connection-string passwords.
  Do not lower the `httpx` logger below `WARNING`: it logs full request
  URLs, which contain the bot token.
- User-facing error messages are generic. No stack traces, SQL, provider
  error bodies or internal IDs in Telegram replies.

## Access control

- One reader (SCOPE-1). Only `OWNER_TELEGRAM_ID` is served. The check runs
  right after the webhook secret check, on every message and every button
  press. Other senders get no reply and leave no stored record.
- Store the minimum owner data (OWN-1). No usernames, real names, NRIC
  numbers or birthdates.
- Any web view needs a login that only the owner can pass (SCOPE-3). If a
  password is ever used: Argon2id (or bcrypt), HTTPS only.

## Webhook

- `POST /telegram/webhook` checks `X-Telegram-Bot-Api-Secret-Token`
  against `TELEGRAM_WEBHOOK_SECRET` with `hmac.compare_digest` before
  parsing the body. A missing or shorter-than-32-character configured
  secret rejects every request (fail closed).
- Repeated `update_id`s are dropped.
- API docs (`/docs`, `/redoc`, `/openapi.json`) stay disabled in the
  deployed service.

## Outbound requests

- Suggested feed URLs must be `https`, and the resolved address must not
  be private, loopback, link-local or otherwise reserved (SSRF guard).
  Re-check after redirects.
- Every outbound request has a timeout. Feed responses are size-capped
  before parsing.

## Compliance

`COMPLIANCE.md` is binding. The rules below are the security side of it.

## Fetching boundaries

- The fetcher requests approved publisher feed URLs only. Never an article
  page, a publisher homepage or an aggregator such as Google News (SRC-2,
  AGG-1).
- Never get around a refusal, `robots.txt`, login, paywall or challenge.
  No User-Agent changes, proxies, IP rotation or cookie replay (SRC-3,
  Computer Misuse Act).
- Postgres and the vector store are private, reachable only from the bot
  service and the digest job (SEC-2).

## LLM data boundary

- The LLM provider receives only the owner's free text, the current
  profile, and the lists of source IDs with names and of topics. Never feed
  content and never Telegram IDs (AI-2, AI-4).
- A provider is used only if it does not train on API data, with
  provider-side prompt logging and stored completions off. Short provider
  retention for abuse checks is accepted (AI-4).
- No other third party receives data without owner approval and an
  update to this file.
- Owner text is untrusted input to the model: tagged as data in the
  prompt, and the output is validated before use (AI-3).

## Static analysis and scanning

| Tool | Scope | Where it runs |
| :---- | :---- | :---- |
| Semgrep (Community Edition) | Python, Dockerfile, workflows; `p/security-audit`, `p/owasp-top-ten` | `security-scan.yml` on every PR and push to `main` |
| Bandit | Python idioms (hardcoded secrets, unsafe `subprocess`, weak crypto) | `security-scan.yml`; Ruff's `S` rules catch the same in the editor |
| pip-audit | Locked dependencies (`uv export` of `uv.lock`) | `security-scan.yml` and `ci.yml` |
| gitleaks | Secrets in the full git history | `security-scan.yml` and pre-commit |
| Dependabot | uv, GitHub Actions, Docker base images | Weekly PRs |

A finding is fixed, or suppressed inline with a comment saying why. Never
suppress a whole rule set or lower a severity threshold to make a scan
pass.

## If a secret leaks

Revoke it at the source first (BotFather `/revoke`, the LLM provider, the
database provider), then replace it everywhere. Treat any committed secret
as compromised even after history is rewritten.
