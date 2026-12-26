# The worker that runs GenerateReel / RegenerateReel / PlanWeek: API image + Node 22, Chromium libraries,
# ffmpeg, Claude Code CLI, the pinned HyperFrames CLI (with its Chrome) pre-installed.
FROM python:3.12-slim-bookworm AS build
COPY --from=ghcr.io/astral-sh/uv:0.5 /uv /usr/local/bin/uv
ENV UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 UV_PYTHON_DOWNLOADS=never
WORKDIR /app/api
COPY api/pyproject.toml api/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY api/ ./
RUN uv sync --frozen --no-dev

FROM python:3.12-slim-bookworm
ARG HYPERFRAMES_VERSION=0.10.69
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates curl gnupg ffmpeg git procps \
      fonts-noto-core fonts-noto-ui-core fonts-smc \
    && curl -fsSL https://deb.nodesource.com/setup_22.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && rm -rf /var/lib/apt/lists/*
# Chromium system libraries (the browser itself is downloaded by HyperFrames below)
RUN npx --yes playwright@latest install-deps chromium && rm -rf /var/lib/apt/lists/*
RUN npm install -g @anthropic-ai/claude-code "hyperframes@${HYPERFRAMES_VERSION}"
RUN useradd --create-home --uid 1000 app && mkdir -p /data/storage /data/work /home/app/.claude && chown -R app:app /data /home/app/.claude
COPY --from=build --chown=app:app /app/api /app/api
COPY --chown=app:app studio /app/studio
ENV PATH=/app/api/.venv/bin:$PATH PYTHONUNBUFFERED=1 STUDIO_DIR=/app/studio WORK_DIR=/data/work STORAGE_DIR=/data/storage
USER app
# Chrome for rendering, downloaded at build time so the first render does not need the network
RUN hyperframes browser ensure
WORKDIR /app/api
HEALTHCHECK --interval=60s --timeout=10s --retries=3 CMD pgrep -f "[r]eels worker" >/dev/null || exit 1
CMD ["reels", "worker", "--loops", "1", "--types", "GenerateReel,RegenerateReel,PlanWeek"]
