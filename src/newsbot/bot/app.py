"""FastAPI webhook service. Command handling arrives in GH-4."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, status

from newsbot.config import Settings, get_settings
from newsbot.security import configure_logging, verify_webhook_secret


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    # Read settings at startup, not at import, so importing the app (as the tests do)
    # never loads the developer's .env.
    configure_logging(get_settings().log_level)
    yield


app = FastAPI(title="newsbot", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)


@app.get("/healthz")
def healthz() -> dict[str, bool]:
    return {"ok": True}


@app.post("/telegram/webhook")
def telegram_webhook(
    settings: Annotated[Settings, Depends(get_settings)],
    x_telegram_bot_api_secret_token: Annotated[str | None, Header()] = None,
) -> dict[str, bool]:
    if not verify_webhook_secret(x_telegram_bot_api_secret_token, settings.telegram_webhook_secret):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")
    # GH-4 parses the update and dispatches commands here.
    return {"ok": True}
