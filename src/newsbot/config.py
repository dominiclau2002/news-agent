"""Settings loaded from the environment (and `.env` locally).

Secrets are `SecretStr`, so printing or logging a Settings object shows `**********`.
Every field is optional here; each stage checks for the values it needs.
"""

from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_USER_AGENT = "NewsAgent/0.1 (+https://github.com/dominiclau2002/news-agent)"


class Settings(BaseSettings):
    # env_ignore_empty: an unset GitHub Actions variable arrives as "", and a copied
    # .env.example has empty values; both should fall back to the defaults below.
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", env_ignore_empty=True
    )

    telegram_bot_token: SecretStr | None = None
    telegram_webhook_secret: SecretStr | None = None
    admin_telegram_ids: str = ""

    database_url: SecretStr | None = None

    llm_provider: str = "anthropic"
    llm_model: str = "claude-opus-5-5"
    anthropic_api_key: SecretStr | None = None
    openai_api_key: SecretStr | None = None
    gemini_api_key: SecretStr | None = None

    feed_user_agent: str = DEFAULT_USER_AGENT
    qdrant_path: str = ".qdrant"
    log_level: str = "INFO"

    @property
    def admin_ids(self) -> frozenset[int]:
        """Numeric Telegram user IDs of admins. Non-numeric entries are ignored."""
        ids = (part.strip() for part in self.admin_telegram_ids.split(","))
        return frozenset(int(part) for part in ids if part.lstrip("-").isdigit())


@lru_cache
def get_settings() -> Settings:
    return Settings()
