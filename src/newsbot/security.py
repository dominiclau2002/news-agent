"""Security helpers: webhook secret check and log redaction. No framework imports."""

import hmac
import logging
import re

from pydantic import SecretStr

MIN_WEBHOOK_SECRET_LENGTH = 32
UVICORN_LOGGERS = ("uvicorn", "uvicorn.error", "uvicorn.access")

_REDACTIONS = [
    # Telegram bot token, also inside api.telegram.org/bot<token>/ URLs
    # (no \b at the start: in ".../bot123:ABC" the "t1" pair is not a word boundary).
    # The colon may also appear URL-encoded as %3A.
    (
        re.compile(r"(?<![0-9])\d{8,10}(?::|%3[Aa])[A-Za-z0-9_-]{35}(?![A-Za-z0-9_-])"),
        "[REDACTED_TELEGRAM_TOKEN]",
    ),
    # Anthropic / OpenAI style keys
    (re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"), "[REDACTED_API_KEY]"),
    # Google API keys
    (re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), "[REDACTED_API_KEY]"),
    # Passwords inside connection strings: scheme://user:password@host (user may be empty)
    (re.compile(r"(\b[a-z][a-z0-9+.-]*://[^:/\s@]*:)[^@\s]+@", re.IGNORECASE), r"\1[REDACTED]@"),
    # Passwords as libpq keywords or query parameters: password=secret
    (re.compile(r"\b(password=)[^\s&;]+", re.IGNORECASE), r"\1[REDACTED]"),
]


def verify_webhook_secret(provided: str | None, expected: SecretStr | None) -> bool:
    """True only if a long-enough secret is configured and the request carries it.

    Uses a constant-time compare. A missing or short configured secret rejects everything,
    so a misconfigured deploy fails closed.
    """
    if expected is None or provided is None:
        return False
    secret = expected.get_secret_value()
    if len(secret) < MIN_WEBHOOK_SECRET_LENGTH:
        return False
    return hmac.compare_digest(provided.encode(), secret.encode())


def redact(text: str) -> str:
    """Mask tokens, API keys and connection-string passwords in a string."""
    for pattern, replacement in _REDACTIONS:
        text = pattern.sub(replacement, text)
    return text


class RedactingFilter(logging.Filter):
    """Logging filter that redacts secrets from the fully formatted message."""

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        record.msg = redact(message)
        record.args = None
        return True


class RedactingFormatter(logging.Formatter):
    """Formatter that redacts the whole output, including tracebacks and stack info.

    The filter alone only sees the message; exception text (for example an httpx error
    that quotes a Bot API URL) is added later by the formatter.
    """

    def format(self, record: logging.LogRecord) -> str:
        return redact(super().format(record))


def configure_logging(level: str = "INFO") -> None:
    """Send all logging, including uvicorn's, through one redacting handler on the root."""
    handler = logging.StreamHandler()
    handler.setFormatter(RedactingFormatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    handler.addFilter(RedactingFilter())
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level.upper())
    # Uvicorn installs its own unredacted handlers; send its records through the root one.
    for name in UVICORN_LOGGERS:
        uvicorn_logger = logging.getLogger(name)
        uvicorn_logger.handlers.clear()
        uvicorn_logger.propagate = True
    # httpx logs full request URLs, which contain the Telegram bot token.
    logging.getLogger("httpx").setLevel(logging.WARNING)
