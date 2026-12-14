# GH-4 — Bot service (owner only)

The GitHub issue is authoritative for the acceptance criteria once it exists; until then they live here and are copied into the issue when it is created.

## Goal

Run the FastAPI webhook service for the one owner.

## Depends on

sprint-0 scaffold (`verify_webhook_secret`), GH-1 (tables).

## Scope

- `OWNER_TELEGRAM_ID` setting (one numeric ID) replaces `ADMIN_TELEGRAM_IDS` (SCOPE-1).
- `POST /telegram/webhook`: secret check first, then the owner check; other senders are dropped with no reply and no stored record. Parse the update, dispatch, always answer 200 for authentic updates; drop repeated `update_id`s.
- `/start` creates the `owner` row and sends the `/privacy` notice once (OWN-2). `/privacy`, `/profile`, `/forgetme` (OWN-3), `/help`.
- `/topics` and `/sources`: inline buttons that edit the current profile in code (prefer, mute, topic weight).
- `callback_data` uses short codes under 64 bytes.
- `Dockerfile` runs as a non-root user; `deploy.yml` builds and deploys on push to `main` with least-privilege permissions; a setup script registers the webhook with `secret_token`.

## Out of scope

Free-text parsing (GH-2), digest and `/now` (GH-3), votes (GH-6).

## Acceptance criteria and verification

- Tests with a fake Telegram client: wrong secret gives 403 and runs nothing; a non-owner update gets no reply and writes nothing; `/forgetme` deletes the owner row, every profile version and all votes; no username or display name is stored.
- Live: `/start`, toggle a topic, see `/profile`.
