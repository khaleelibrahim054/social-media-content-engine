import uuid
from datetime import datetime
from typing import Any

from reels.dtos.base import CamelModel
from reels.dtos.reel import FeedbackDto, ReelVersionDto


class GeneratedMedia(CamelModel):
    """Where a generated version's files are in storage (all empty until the render step exists)."""

    durations: dict[str, Any] = {}
    check_problems: list[str] = []
    video_key: str | None = None
    preview_key: str | None = None
    thumbnail_key: str | None = None
    size_bytes: int | None = None
    duration_sec: float | None = None
    generation_log_key: str | None = None


class GenerationInput(CamelModel):
    """Everything a generation run starts from (spec §7 inputs)."""

    reel_id: uuid.UUID
    page_id: uuid.UUID
    page_name: str
    page_profile: dict[str, Any]
    brief: dict[str, Any]
    version: int  # the version being produced
    feedback: list[FeedbackDto]
    previous: ReelVersionDto | None


class PublishInput(CamelModel):
    reel_id: uuid.UUID
    version: int
    page_id: uuid.UUID
    ig_user_id: str | None
    ig_access_token_cipher: str | None
    caption: str
    hashtags: list[str]
    video_key: str | None
    ig_container_id: str | None
    ig_media_id: str | None
    permalink: str | None


class NotificationReel(CamelModel):
    reel_id: uuid.UUID
    title: str
    page_name: str
    timezone: str
    telegram_chat_id: int | None
    scheduled_at: datetime
