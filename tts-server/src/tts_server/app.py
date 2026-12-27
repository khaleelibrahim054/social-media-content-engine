"""FastAPI app: GET /health, GET /voices, POST /synthesize."""

import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

from tts_server.config import Settings
from tts_server.engine import SpeechEngine
from tts_server.engine_factory import build_engine
from tts_server.normalise import normalise
from tts_server.wav import encode_wav


class SynthesizeRequest(BaseModel):
    text: str
    voice: str
    emotion: str
    style: str | None = None


def _bad(message: str) -> JSONResponse:
    return JSONResponse({"detail": message}, status_code=422)


def create_app(settings: Settings, engine: SpeechEngine | None = None) -> FastAPI:
    lock = threading.Lock()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.engine = engine
        app.state.load_error = None
        if engine is None:
            try:
                built = build_engine(settings)
                await run_in_threadpool(built.load)
                app.state.engine = built
            except Exception as exc:
                app.state.load_error = str(exc)
        yield

    app = FastAPI(title="tts-server", lifespan=lifespan)

    @app.get("/health")
    async def health() -> JSONResponse:
        loaded = app.state.engine is not None
        body: dict[str, object] = {
            "status": "ok" if loaded else "error",
            "provider": settings.tts_provider,
            "model_loaded": loaded,
        }
        if settings.tts_provider == "mozhi":
            body["backend"] = settings.mozhi_backend
        if not loaded:
            body["error"] = app.state.load_error or "model not loaded"
        return JSONResponse(body, status_code=200 if loaded else 503)

    @app.get("/voices")
    async def voices() -> dict[str, list[str]]:
        return {
            "voices": settings.voices,
            "emotions": settings.emotions,
            "styles": settings.styles,
        }

    def _run(text: str, voice: str, emotion: str, style: str | None) -> bytes:
        with lock:
            samples, rate = app.state.engine.synthesize(text, voice, emotion, style)
        return encode_wav(samples, rate)

    @app.post("/synthesize")
    async def synthesize(req: SynthesizeRequest) -> Response:
        if not req.text.strip():
            return _bad("text must not be empty")
        if len(req.text) > settings.max_text_chars:
            return _bad(f"text is longer than {settings.max_text_chars} characters")
        if req.voice not in settings.voices:
            return _bad(f"unknown voice '{req.voice}'; choose one of {settings.voices}")
        if req.emotion not in settings.emotions:
            return _bad(f"unknown emotion '{req.emotion}'; choose one of {settings.emotions}")
        if req.style is not None and req.style not in settings.styles:
            return _bad(f"unknown style '{req.style}'; choose one of {settings.styles}")
        if app.state.engine is None:
            return JSONResponse({"detail": "model not loaded"}, status_code=503)
        data = await run_in_threadpool(_run, normalise(req.text), req.voice, req.emotion, req.style)
        return Response(content=data, media_type="audio/wav")

    return app
