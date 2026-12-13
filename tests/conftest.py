import logging

import pytest

from newsbot.config import get_settings
from newsbot.security import UVICORN_LOGGERS


@pytest.fixture(autouse=True)
def isolated_env(monkeypatch, tmp_path):
    """Run every test without the developer's .env or real secrets."""
    monkeypatch.chdir(tmp_path)
    for name in (
        "TELEGRAM_BOT_TOKEN",
        "TELEGRAM_WEBHOOK_SECRET",
        "ADMIN_TELEGRAM_IDS",
        "DATABASE_URL",
        "ANTHROPIC_API_KEY",
        "OPENAI_API_KEY",
        "GEMINI_API_KEY",
        "LLM_PROVIDER",
        "LLM_MODEL",
        "FEED_USER_AGENT",
        "LOG_LEVEL",
        "QDRANT_PATH",
    ):
        monkeypatch.delenv(name, raising=False)
    # A Settings object cached elsewhere could carry values from another directory.
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def restore_logging():
    """configure_logging replaces handlers; put them back so pytest's log capture keeps working."""
    loggers = [logging.getLogger(), logging.getLogger("httpx")]
    loggers += [logging.getLogger(name) for name in UVICORN_LOGGERS]
    saved = [(lg, list(lg.handlers), lg.level, lg.propagate) for lg in loggers]
    yield
    for lg, handlers, level, propagate in saved:
        lg.handlers[:] = handlers
        lg.setLevel(level)
        lg.propagate = propagate
