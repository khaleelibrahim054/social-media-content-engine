import uuid
from datetime import datetime
from typing import Any

from pydantic import Field

from reels.constants.limits import COMMENT_MAX_LENGTH, PAGE_SIZE_DEFAULT, PAGE_SIZE_MAX, REASON_MAX_LENGTH
from reels.dtos.audit import AuditEntryDto
from reels.dtos.base import CamelModel
from reels.enums.feedback_source import FeedbackSource
from reels.enums.reel_status import ReelStatus


class ReelFilter(CamelModel):
    page_id: uuid.UUID | None = None
    status: ReelStatus | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    descending: bool = False
    limit: int = Field(default=PAGE_SIZE_DEFAULT, ge=1, le=PAGE_SIZE_MAX)
    offset: int = Field(default=0, ge=0)


class ReelVersionDto(CamelModel):
    version: int
    script: dict[str, Any]
    caption: str
    hashtags: list[str]
    durations: dict[str, Any]
    check_problems: list[str]
    video_key: str | None
    preview_key: str | None
    thumbnail_key: str | None
    size_bytes: int | None
    duration_sec: float | None
    changes_summary: str | None
    generation_log_key: str | None
    created_by: uuid.UUID | None
    created_at: datetime


class FeedbackDto(CamelModel):
    id: uuid.UUID
    version: int
    user_id: uuid.UUID | None
    source: FeedbackSource
    comment: str
    applied_in_version: int | None
    created_at: datetime


class ReelDto(CamelModel):
    id: uuid.UUID
    page_id: uuid.UUID
    page_name: str
    title: str
    status: ReelStatus
    scheduled_at: datetime
    current_version: int
    approved_version: int | None
    approved_at: datetime | None
    published_at: datetime | None
    permalink: str | None
    last_error: str | None
    overdue: bool  # derived: waiting for approval and past its slot


class ReelListDto(CamelModel):
    items: list[ReelDto]
    total: int


class ReelDetailDto(CamelModel):
    reel: ReelDto
    brief: dict[str, Any]
    versions: list[ReelVersionDto]
    feedback: list[FeedbackDto]
    timeline: list[AuditEntryDto]


class CalendarItemDto(CamelModel):
    reel_id: uuid.UUID
    page_id: uuid.UUID
    page_name: str
    title: str
    status: ReelStatus
    scheduled_at: datetime


class MediaUrlsDto(CamelModel):
    video_url: str | None
    preview_url: str | None
    thumbnail_url: str | None


class ReelCreateDto(CamelModel):
    page_id: uuid.UUID
    title: str = Field(min_length=1, max_length=255)
    goal: str = Field(default="", max_length=COMMENT_MAX_LENGTH)
    hook: str = Field(default="", max_length=COMMENT_MAX_LENGTH)
    topic: str = Field(default="", max_length=255)
    length_sec: int = Field(default=30, ge=5, le=90)
    scheduled_at: datetime | None = None  # None = next free slot


class ApproveDto(CamelModel):
    version: int = Field(ge=1)


class CommentDto(CamelModel):
    version: int = Field(ge=1)
    comment: str = Field(min_length=1, max_length=COMMENT_MAX_LENGTH)


class RescheduleDto(CamelModel):
    scheduled_at: datetime | None = None
    next_free_slot: bool = False


class DropDto(CamelModel):
    reason: str = Field(min_length=1, max_length=REASON_MAX_LENGTH)


class RegenerateDto(CamelModel):
    reason: str = Field(min_length=1, max_length=REASON_MAX_LENGTH)
