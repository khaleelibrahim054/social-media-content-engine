import uuid
from datetime import datetime, time
from typing import Any

from pydantic import Field

from reels.constants.limits import NAME_MAX_LENGTH, SLUG_PATTERN, WEEKDAY_MAX, WEEKDAY_MIN
from reels.domain.page_profile import PageProfile
from reels.dtos.base import CamelModel


class SlotDto(CamelModel):
    id: uuid.UUID
    weekday: int
    local_time: time
    active: bool


class SlotWriteDto(CamelModel):
    weekday: int = Field(ge=WEEKDAY_MIN, le=WEEKDAY_MAX)
    local_time: time
    active: bool = True


class PageDto(CamelModel):
    """Tokens are write-only: the API says whether one is stored and when it expires, never the value."""

    id: uuid.UUID
    name: str
    slug: str
    timezone: str
    profile: dict[str, Any]
    ig_user_id: str | None
    ig_connected: bool
    ig_token_expires_at: datetime | None
    telegram_chat_id: int | None
    active: bool
    created_at: datetime


class PageWriteDto(CamelModel):
    name: str = Field(min_length=1, max_length=NAME_MAX_LENGTH)
    slug: str = Field(min_length=1, max_length=NAME_MAX_LENGTH, pattern=SLUG_PATTERN)
    timezone: str = "Asia/Kolkata"
    profile: PageProfile
    ig_user_id: str | None = None
    ig_access_token: str | None = None  # write-only; empty/None keeps the stored token
    ig_token_expires_at: datetime | None = None
    telegram_chat_id: int | None = None
    active: bool = True


class AssetDto(CamelModel):
    name: str
    url: str


class TestResultDto(CamelModel):
    ok: bool
    detail: str | None = None
