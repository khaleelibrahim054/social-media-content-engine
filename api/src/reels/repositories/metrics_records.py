import uuid
from datetime import datetime
from typing import Any

from reels.dtos.base import CamelModel


class SnapshotRecord(CamelModel):
    taken_at: datetime
    views: int
    reach: int
    likes: int
    comments: int
    shares: int
    saved: int
    reels_skip_rate: float | None


class PublishedReelRecord(CamelModel):
    """A published reel with the page timezone and its newest snapshot (None before the first collection)."""

    reel_id: uuid.UUID
    page_id: uuid.UUID
    title: str
    permalink: str | None
    published_at: datetime
    timezone: str
    brief: dict[str, Any]
    latest: SnapshotRecord | None
