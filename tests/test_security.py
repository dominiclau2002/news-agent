import logging
import sys

import pytest
from pydantic import SecretStr

from newsbot.config import Settings
from newsbot.security import (
    UVICORN_LOGGERS,
    RedactingFilter,
    RedactingFormatter,
    configure_logging,
    redact,
    verify_webhook_secret,
)

GOOD_SECRET = "s" * 40
FAKE_TOKEN = "123456789:" + "A" * 35
# Built at runtime so no key-shaped literal sits in the source for secret scanners.
FAKE_API_KEY = "sk-ant-" + "fake" * 5


def test_webhook_secret_accepts_exact_match():
    assert verify_webhook_secret(GOOD_SECRET, SecretStr(GOOD_SECRET))


def test_webhook_secret_rejects_mismatch_and_missing():
    assert not verify_webhook_secret("wrong", SecretStr(GOOD_SECRET))
    assert not verify_webhook_secret(None, SecretStr(GOOD_SECRET))
    assert not verify_webhook_secret(GOOD_SECRET, None)


def test_webhook_secret_fails_closed_when_configured_secret_is_short():
    assert not verify_webhook_secret("short", SecretStr("short"))


def test_redact_masks_tokens_keys_and_db_passwords():
    text = (
        f"GET https://api.telegram.org/bot{FAKE_TOKEN}/sendMessage "
        "key=sk-ant-abcdefghijklmnopqrstuvwxyz "
        "db=postgresql://app:hunter2@db.example.com/news"
    )
    out = redact(text)
    assert FAKE_TOKEN not in out
    assert "sk-ant-abcdefghijklmnopqrstuvwxyz" not in out
    assert "hunter2" not in out
    assert "postgresql://app:[REDACTED]@db.example.com/news" in out


@pytest.mark.parametrize(
    ("text", "secret"),
    [
        ("key=AIza" + "B" * 35, "B" * 35),
        (FAKE_TOKEN.replace(":", "%3A"), "A" * 35),
        ("redis://:hunter2@cache:6379/0", "hunter2"),
        ("POSTGRESQL://app:hunter2@db/news", "hunter2"),
        ("host=db user=app password=hunter2 dbname=news", "hunter2"),
        ("postgresql://db/news?user=app&password=hunter2", "hunter2"),
    ],
)
def test_redact_masks_other_key_and_password_forms(text, secret):
    assert secret not in redact(text)


def test_logging_formatter_redacts_tracebacks():
    try:
        raise RuntimeError(f"error for url https://api.telegram.org/bot{FAKE_TOKEN}/sendMessage")
    except RuntimeError:
        exc_info = sys.exc_info()
    record = logging.LogRecord("t", logging.ERROR, __file__, 1, "send failed", None, exc_info)
    out = RedactingFormatter().format(record)
    assert "RuntimeError" in out
    assert FAKE_TOKEN not in out


def test_logging_filter_redacts_formatted_args():
    record = logging.LogRecord("t", logging.INFO, __file__, 1, "token=%s", (FAKE_TOKEN,), None)
    RedactingFilter().filter(record)
    assert FAKE_TOKEN not in record.getMessage()


def test_settings_hide_secrets_when_printed():
    settings = Settings(telegram_bot_token=FAKE_TOKEN, anthropic_api_key=FAKE_API_KEY)
    shown = repr(settings) + str(settings.model_dump())
    assert FAKE_TOKEN not in shown
    assert FAKE_API_KEY not in shown


def test_admin_ids_parse_numbers_only():
    settings = Settings(admin_telegram_ids="123, 456 ,abc,,-789")
    assert settings.admin_ids == frozenset({123, 456, -789})


def test_empty_values_fall_back_to_defaults(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "")
    monkeypatch.setenv("LLM_MODEL", "")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "")
    settings = Settings()
    assert settings.llm_provider == "anthropic"
    assert settings.llm_model == "claude-opus-5-5"
    assert settings.telegram_bot_token is None


def test_configure_logging_routes_uvicorn_through_the_redacting_handler():
    for name in UVICORN_LOGGERS:
        logging.getLogger(name).addHandler(logging.NullHandler())
        logging.getLogger(name).propagate = False
    configure_logging()
    for name in UVICORN_LOGGERS:
        assert logging.getLogger(name).handlers == []
        assert logging.getLogger(name).propagate
    (handler,) = logging.getLogger().handlers
    assert isinstance(handler.formatter, RedactingFormatter)
