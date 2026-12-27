"""Builds the engine named by TTS_PROVIDER. Provider modules are imported lazily, so the Mozhi code
(and its heavy packages) is never touched when another provider is configured."""

from tts_server.config import Settings
from tts_server.engine import SpeechEngine


def build_engine(settings: Settings) -> SpeechEngine:
    if settings.tts_provider == "google":
        from tts_server.google_engine import GoogleTtsEngine

        return GoogleTtsEngine(settings)
    from tts_server.mozhi_adapter import MozhiEngine

    return MozhiEngine(settings)
