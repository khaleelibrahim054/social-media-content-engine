from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from reels.db.base import Entity


class SceneAudioCache(Entity):
    __tablename__ = "scene_audio_cache"

    # sha256 of voice + emotion + style + text + tts model version
    hash: Mapped[str] = mapped_column(String(64), unique=True)
    audio_key: Mapped[str] = mapped_column(String(255))
    duration_sec: Mapped[float]
