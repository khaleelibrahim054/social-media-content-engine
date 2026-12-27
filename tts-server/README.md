# tts-server

Small FastAPI service that synthesises Malayalam speech. The engine is picked with `TTS_PROVIDER`:
`mozhi` (Mozhi-TTS loaded once, self-hosted) or `google` (Google Cloud Text-to-Speech `ml-IN` over REST).
Only the chosen provider's packages are installed (`uv sync --extra mozhi|google`).

- `POST /synthesize` `{text, voice, emotion, style|null}` -> `audio/wav` (numbers are spoken as Malayalam words)
- `GET /voices`, `GET /health` (503 when the model failed to load)
- Config: see `.env.example` (`TTS_PROVIDER`, `MOZHI_BACKEND=onnx|torch`, `MOZHI_MODEL_DIR`, `HF_TOKEN`,
  `GOOGLE_TTS_API_KEY`, `GOOGLE_TTS_VOICE_MAP`, ...)

```bash
uv sync                      # tests need no Mozhi packages
uv sync --extra google       # Google provider
uv sync --extra mozhi        # Mozhi provider (the model is gated; set HF_TOKEN)
uv pip install git+https://huggingface.co/nuhmanpk/mozhi-tts   # then the Mozhi package itself
uv run uvicorn tts_server.main:app --port 8001
uv run ruff check . && uv run ruff format --check . && uv run pytest -q
```

All Mozhi calls live in `src/tts_server/mozhi_adapter.py`, all Google calls in `src/tts_server/google_engine.py`;
`src/tts_server/engine_factory.py` picks one.
