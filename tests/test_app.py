import importlib
import logging

import pytest
from fastapi.testclient import TestClient

import newsbot.bot.app
from newsbot.bot.app import app
from newsbot.config import Settings, get_settings
from newsbot.security import RedactingFormatter

SECRET = "w" * 40
HEADER = "X-Telegram-Bot-Api-Secret-Token"


@pytest.fixture
def client():
    yield TestClient(app)
    app.dependency_overrides.clear()


def use_settings(**values):
    app.dependency_overrides[get_settings] = lambda: Settings(**values)


def test_healthz(client):
    assert client.get("/healthz").json() == {"ok": True}


def test_webhook_rejects_missing_and_wrong_secret(client):
    use_settings(telegram_webhook_secret=SECRET)
    assert client.post("/telegram/webhook", json={}).status_code == 403
    assert client.post("/telegram/webhook", json={}, headers={HEADER: "nope"}).status_code == 403


def test_webhook_checks_secret_before_reading_the_body(client):
    use_settings(telegram_webhook_secret=SECRET)
    response = client.post(
        "/telegram/webhook", content=b"not json", headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 403


def test_webhook_accepts_correct_secret(client):
    use_settings(telegram_webhook_secret=SECRET)
    response = client.post("/telegram/webhook", json={"update_id": 1}, headers={HEADER: SECRET})
    assert response.status_code == 200


def test_webhook_fails_closed_without_configured_secret(client):
    use_settings()
    assert client.post("/telegram/webhook", json={}, headers={HEADER: SECRET}).status_code == 403


def test_api_docs_are_not_exposed(client):
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert client.get(path).status_code == 404


def test_importing_the_app_does_not_load_settings():
    get_settings.cache_clear()
    importlib.reload(newsbot.bot.app)
    assert get_settings.cache_info().currsize == 0


def test_startup_installs_redacting_log_handler():
    root = logging.getLogger()
    with TestClient(app):
        assert any(isinstance(h.formatter, RedactingFormatter) for h in root.handlers)
