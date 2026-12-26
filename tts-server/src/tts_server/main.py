"""ASGI entry point: `uvicorn tts_server.main:app`."""

from tts_server.app import create_app
from tts_server.config import Settings

app = create_app(Settings())
