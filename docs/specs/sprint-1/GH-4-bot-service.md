# GH-4 — Bot service

The GitHub issue is authoritative for the acceptance criteria once it exists; until then they live here and are copied into the issue when it is created.

## Goal

Run the FastAPI webhook service so users can register and choose topics.

## Depends on

sprint-0 scaffold (`verify_webhook_secret`), GH-1 (tables).

## Scope

- `POST /telegram/webhook`: secret check first, parse the update, dispatch, always answer 200 for authentic updates; drop repeated `update_id`s.
- `/start`: create the user as `pending` (no username or display name stored, USR-2) and send each admin Approve/Reject buttons that show the name from the live update. Admin taps set `active` or `blocked` and notify the user. Approval sends the `/privacy` notice (TRN-1).
- `/privacy` and `/forgetme` (TRN-1, TRN-5).
- `/topics`: inline keyboard of topics; tapping toggles `user_topics`. `/addtopic <name> <query>` creates and subscribes.
- `callback_data` uses short codes (`t:12`, `u:ok:123`) under 64 bytes, and every button press re-checks the presser's role and status.
- `Dockerfile` runs as a non-root user; `deploy.yml` builds and deploys on push to `main` with least-privilege permissions; a setup script registers the webhook with `secret_token`.

## Out of scope

Source suggestions, mute/prefer, `/now`.

## Acceptance criteria and verification

- Tests with a fake Telegram client: wrong secret gives 403 and runs nothing; a pending user cannot change topics; a non-admin cannot approve.
- Live: register, get approved, toggle a topic.
