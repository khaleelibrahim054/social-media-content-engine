"""Settings: the only reader of the environment."""

from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


def _split(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    mozhi_backend: Literal["onnx", "torch"] = "onnx"
    mozhi_model_dir: str = "models/mozhi"
    hf_token: str = ""
    tts_voices: str = "Thara"
    tts_emotions: str = "neutral,happy,sad,angry"
    tts_styles: str = "news"
    max_text_chars: int = 600

    @property
    def voices(self) -> list[str]:
        return _split(self.tts_voices)

    @property
    def emotions(self) -> list[str]:
        return _split(self.tts_emotions)

    @property
    def styles(self) -> list[str]:
        return _split(self.tts_styles)
