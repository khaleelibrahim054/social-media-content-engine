FROM python:3.12-slim-bookworm
COPY --from=ghcr.io/astral-sh/uv:0.5 /uv /usr/local/bin/uv
# mozhi (self-hosted model) or google (Cloud Text-to-Speech API): only the chosen provider is installed.
ARG TTS_PROVIDER=mozhi
RUN case "$TTS_PROVIDER" in mozhi|google) ;; *) echo "TTS_PROVIDER must be mozhi or google"; exit 1;; esac; \
    extra=""; [ "$TTS_PROVIDER" = mozhi ] && extra="git libsndfile1 espeak-ng"; \
    apt-get update && apt-get install -y --no-install-recommends curl $extra \
    && rm -rf /var/lib/apt/lists/* && useradd --create-home --uid 1000 app && mkdir -p /models/mozhi && chown -R app:app /models && mkdir -p /app && chown app:app /app
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never PYTHONUNBUFFERED=1 MOZHI_MODEL_DIR=/models/mozhi TTS_PROVIDER=$TTS_PROVIDER
WORKDIR /app
COPY --chown=app:app tts-server/pyproject.toml tts-server/uv.lock tts-server/README.md ./
COPY --chown=app:app tts-server/src ./src
USER app
RUN uv sync --frozen --no-dev --extra "$TTS_PROVIDER"
ENV PATH=/app/.venv/bin:$PATH
# Mozhi only: the gated package needs the Hugging Face token as a BuildKit secret (never stored in a layer);
# the model files themselves are downloaded into the `models` volume by `make tts-install`.
RUN --mount=type=secret,id=hf_token,uid=1000,required=false \
    if [ "$TTS_PROVIDER" != mozhi ]; then echo "TTS_PROVIDER=$TTS_PROVIDER: skipping Mozhi"; exit 0; fi; \
    test -s /run/secrets/hf_token || { echo "hf_token build secret missing (set HF_TOKEN in .env)"; exit 1; }; \
    uv pip install "git+https://user:$(cat /run/secrets/hf_token)@huggingface.co/nuhmanpk/mozhi-tts" \
    && find /app/.venv -name direct_url.json -delete
EXPOSE 8100
HEALTHCHECK --interval=30s --timeout=10s --start-period=180s --retries=5 \
  CMD curl -fsS http://localhost:8100/health || exit 1
CMD ["uvicorn", "tts_server.main:app", "--host", "0.0.0.0", "--port", "8100"]
