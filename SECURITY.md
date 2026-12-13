# Security

## Reporting a vulnerability

Please report security issues privately through GitHub: **Security → Report a vulnerability** on this repository. Do not open a public issue for anything that could expose user data, tokens or the bot.

## How secrets are handled

- Secrets are read only from environment variables: `.env` locally (gitignored), GitHub Actions secrets in CI, and the host's secret manager in production. `.env.example` lists the names with no values.
- Settings load secrets as `SecretStr`, so they are masked if a settings object is printed or logged.
- Log output, including exception tracebacks and uvicorn's own logs, passes through redaction that masks Telegram bot tokens, common API key formats and passwords in connection strings.
- Telegram webhook requests must carry `X-Telegram-Bot-Api-Secret-Token`, checked with a constant-time compare before any processing.
- Commits are scanned for secrets by gitleaks, locally (pre-commit) and in CI. GitHub secret scanning and push protection should be turned on for the repository.

## If a secret leaks

1. Revoke it at the source first (BotFather `/revoke`, the LLM provider's console, the database provider).
2. Replace it in `.env`, GitHub Actions secrets and the host.
3. Removing it from git history is not enough on its own: treat any committed secret as compromised.

## Repository settings to enable

- Secret scanning and push protection.
- Dependabot alerts and security updates.
- Branch protection on `main`: require the CI and Security Scan checks (`semgrep`, `python-sast`, `gitleaks`) to pass.
- Private vulnerability reporting.
