# Lessons

Hard-won patterns and corrections. Read by every agent session at the
start (see `CLAUDE.md` "Before You Start"). This file is **human-owned** —
agents propose entries in-session for review, but never write to this file
directly. See the file integrity rule in `CLAUDE.md`.

Add an entry whenever an agent gets corrected on something that's likely
to recur — not one-off typos, but patterns: a wrong assumption about the
stack, a repeated misreading of a doc, a shortcut that seemed reasonable
but wasn't.

## Format

```
### [Short title]
**Date:** YYYY-MM-DD
**What happened:** One or two sentences on the mistake.
**Fix:** What the correct approach is.
**Watch for:** The signal that should trigger this lesson next time.
```

---

### Telegram tokens hide inside URLs without a word boundary
**Date:** 2026-12-13
**What happened:** The first log-redaction pattern used `\b` before the
token, so `https://api.telegram.org/bot<token>/sendMessage` slipped
through: `t` and the first digit are both word characters, so there is no
boundary between them.
**Fix:** Match the token with `(?<![0-9])` before it instead of `\b`, and
keep a test that redacts a full Bot API URL.
**Watch for:** Any new secret pattern that can appear glued to other
letters, such as inside a URL path.

### Never read settings at import time
**Date:** 2026-12-13
**What happened:** `bot/app.py` called `get_settings()` at module level to configure logging, so pytest read the developer's real `.env` while collecting tests, before the isolation fixture ran, and cached it.
**Fix:** Read settings inside a FastAPI lifespan or the function that needs them, and clear the `get_settings` cache in `conftest.py`.
**Watch for:** Any module-level call to `get_settings()`, `Settings()` or `os.environ`, especially in modules the tests import.