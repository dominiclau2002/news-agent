FROM python:3.15-slim@sha256:0f67aa500f18586fe4e9bb124c4431661e28e5254fddab76027fc8b8fc751b8a

COPY --from=astral/uv:0.13.15@sha256:9e1afff0fa28872489c48436636abdb8b81f1a7cb4ad2052e73cb28b834f0027 /uv /uvx /bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

RUN useradd --create-home --uid 10001 app

# No dev tools and no vector store (the `vector` group is for the digest job).
# Install locked dependencies first so this layer is cached between code changes.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-default-groups --no-install-project

COPY src ./src
RUN uv sync --locked --no-default-groups --no-editable

USER app

ENV PATH="/app/.venv/bin:$PATH" \
    PORT=8080
EXPOSE 8080

# Secrets are injected at runtime by the host; none are baked into the image.
CMD ["sh", "-c", "exec uvicorn newsbot.bot.app:app --host 0.0.0.0 --port ${PORT} --no-server-header"]
