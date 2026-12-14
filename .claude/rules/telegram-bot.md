---
paths:
  - "src/newsbot/bot/**"
---

- The webhook verifies the secret header first (see `security.md`), then
  checks that the sender is `OWNER_TELEGRAM_ID` (SCOPE-1). Any other
  sender is dropped: no reply, no stored record, a log line with counts
  only. Then it parses the update, dispatches, and answers 200 for every
  authentic update so Telegram does not retry. Work that can fail is
  caught and logged, never turned into a non-200 for an authentic update.
- Identify the owner by `from.id` (int). Never store usernames or display
  names.
- Commands: `/start` (sends the `/privacy` notice once), `/topics` and
  `/sources` (inline buttons that edit the profile directly), `/profile`
  (current profile in plain text), `/now` (today's digest), `/privacy`,
  `/forgetme`. Any other text message is free-text preference input for
  the LLM parser; the reply shows the proposed change with Confirm and
  Cancel buttons (AI-3).
- Digest items follow ART-4, built only from escaped stored fields:

  ```
  <b>{headline}</b>
  {excerpt}
  By {author} · {publisher} · {date}
  <a href="{link}">Read at {publisher}</a>
  ```

  Leave out the "By {author}" part when the feed gives no author. Never
  send publisher HTML or LLM output as markup (ART-5).
- Each item has thumbs-up and thumbs-down buttons (`f:u:<item_id>`,
  `f:d:<item_id>`). A vote is stored and acknowledged with
  `answerCallbackQuery`; it never calls the LLM.
- `callback_data` is a short code under 64 bytes. Never put names, URLs or
  free text in it.
- Messages stay under 4,096 characters; split longer ones. Honour
  `retry_after` on 429 and keep to about 1 message per second.
- Bot commands are lowercase with no separators and are listed in
  `/help`. Adding a command updates `/help` and the README in the same PR.
