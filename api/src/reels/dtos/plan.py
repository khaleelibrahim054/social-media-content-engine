import uuid
from datetime import datetime

from pydantic import Field

from reels.constants.limits import PLAN_ITEM_TEXT_MAX_LENGTH, REEL_LENGTH_MAX_SEC, REEL_LENGTH_MIN_SEC
from reels.dtos.base import CamelModel
from reels.enums.plan_item_source import PlanItemSource


class PlanItemDto(CamelModel):
    id: uuid.UUID
    page_id: uuid.UUID
    title: str
    goal: str
    hook: str
    topic: str
    length_sec: int
    scheduled_at: datetime | None
    source: PlanItemSource
    used: bool


class PlanItemWriteDto(CamelModel):
    title: str = Field(min_length=1, max_length=255)
    goal: str = Field(default="", max_length=PLAN_ITEM_TEXT_MAX_LENGTH)
    hook: str = Field(default="", max_length=PLAN_ITEM_TEXT_MAX_LENGTH)
    topic: str = Field(default="", max_length=255)
    length_sec: int = Field(default=30, ge=REEL_LENGTH_MIN_SEC, le=REEL_LENGTH_MAX_SEC)
    scheduled_at: datetime | None = None
