# tts-server

Small FastAPI service that loads Mozhi-TTS once and synthesises Malayalam speech.

- `POST /synthesize` `{text, voice, emotion, style|null}` -> `audio/wav` (numbers are spoken as Malayalam words)
- `GET /voices`, `GET /health` (503 when the model failed to load)
- Config: see `.env.example` (`MOZHI_BACKEND=onnx|torch`, `MOZHI_MODEL_DIR`, `HF_TOKEN`, ...)

```bash
uv sync                      # tests need no Mozhi packages
uv sync --extra onnx         # on the VPS (the Mozhi model is gated; set HF_TOKEN)
uv pip install git+https://huggingface.co/nuhmanpk/mozhi-tts   # then the Mozhi package itself
uv run uvicorn tts_server.main:app --port 8001
uv run ruff check . && uv run ruff format --check . && uv run pytest -q
```

All Mozhi calls live in `src/tts_server/mozhi_adapter.py`.
