# One image for api, worker (non-generation queues), scheduler, bot and the one-shot migration job.
FROM python:3.12-slim-bookworm AS build
COPY --from=ghcr.io/astral-sh/uv:0.5 /uv /usr/local/bin/uv
ENV UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 UV_PYTHON_DOWNLOADS=never
WORKDIR /app/api
COPY api/pyproject.toml api/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY api/ ./
RUN uv sync --frozen --no-dev

FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg curl procps \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 1000 app \
    && mkdir -p /data/storage /data/work && chown -R app:app /data
COPY --from=build --chown=app:app /app/api /app/api
COPY --chown=app:app studio /app/studio
ENV PATH=/app/api/.venv/bin:$PATH PYTHONUNBUFFERED=1 STUDIO_DIR=/app/studio WORK_DIR=/data/work STORAGE_DIR=/data/storage
USER app
WORKDIR /app/api
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
  CMD curl -fsS http://localhost:8000/api/v1/health || exit 1
CMD ["uvicorn", "reels.main:app", "--host", "0.0.0.0", "--port", "8000"]
