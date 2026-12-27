"""Settings: the only reader of the environment."""

from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


def _split(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Which engine speaks: "mozhi" (self-hosted, >= 8 GB RAM) or "google" (Cloud TTS API).
    tts_provider: Literal["mozhi", "google"] = "mozhi"
    mozhi_backend: Literal["onnx", "torch"] = "onnx"
    mozhi_model_dir: str = "models/mozhi"
    hf_token: str = ""
    tts_voices: str = "Thara"
    tts_emotions: str = "neutral,happy,sad,angry"
    tts_styles: str = "news"
    max_text_chars: int = 600
    # Service-account JSON key file (preferred) or an API key; one of the two.
    google_tts_credentials_file: str = ""
    google_tts_api_key: str = ""
    google_tts_url: str = "https://texttospeech.googleapis.com/v1"
    google_tts_language: str = "ml-IN"
    # Logical voice (what the app and page profiles use) = Google voice name, comma separated.
    google_tts_voice_map: str = "Thara=ml-IN-Wavenet-A"
    google_tts_sample_rate: int = 24000
    google_tts_timeout_sec: int = 60

    @property
    def voices(self) -> list[str]:
        return _split(self.tts_voices)

    @property
    def emotions(self) -> list[str]:
        return _split(self.tts_emotions)

    @property
    def styles(self) -> list[str]:
        return _split(self.tts_styles)

    @property
    def google_voice_map(self) -> dict[str, str]:
        pairs = (item.split("=", 1) for item in _split(self.google_tts_voice_map) if "=" in item)
        return {name.strip(): voice.strip() for name, voice in pairs}
