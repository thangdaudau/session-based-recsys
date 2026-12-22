FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-default-groups --no-cache

COPY src/demo_realbased/backend src/demo_realbased/backend
RUN mkdir -p /data/event_log && useradd --create-home demo && chown demo /data/event_log
USER demo

ENV DEMO_DATA_FOLDER=/data
EXPOSE 8000
CMD [".venv/bin/uvicorn", "demo_realbased.backend.main:app", "--app-dir", "src", "--host", "0.0.0.0", "--port", "8000"]
