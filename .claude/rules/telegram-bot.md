---
paths:
  - "src/newsbot/bot/**"
---

- The webhook verifies the secret header first (see `security.md`), then
  parses the update, dispatches, and answers 200 for every authentic
  update so Telegram does not retry. Work that can fail is caught and
  logged, never turned into a non-200 for an authentic update.
- Identify users by `from.id` (int). Store `username` for display only.
- `callback_data` is a short code under 64 bytes: `t:12` (toggle topic
  12), `s:mute:7`, `u:ok:123`. Never put names, URLs or free text in it.
- Every button press re-checks the presser's role and status in the
  service layer before acting.
- Replies use `parse_mode=HTML`, built only from escaped values. Never send
  LLM output or user input as markup.
- Messages stay under 4,096 characters; split longer ones. Honour
  `retry_after` on 429 and keep to about 1 message per second per chat.
- Bot commands are lowercase with no separators and are listed in
  `/help`. Adding a command updates `/help` and the README in the same PR.
