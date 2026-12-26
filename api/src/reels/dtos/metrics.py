import uuid
from datetime import datetime

from reels.dtos.base import CamelModel


class SnapshotDto(CamelModel):
    taken_at: datetime
    views: int
    reach: int
    likes: int
    comments: int
    shares: int
    saved: int
    reels_skip_rate: float | None


class ReelMetricsDto(CamelModel):
    reel_id: uuid.UUID
    page_id: uuid.UUID
    title: str
    permalink: str | None
    published_at: datetime
    latest: SnapshotDto | None
    engagement_rate: float | None
    series: list[SnapshotDto]


class ReelMetricsPageDto(CamelModel):
    items: list[ReelMetricsDto]
    total: int


class BestTimeDto(CamelModel):
    weekday: int
    hour: int
    average_views: float


class MetricsOverviewDto(CamelModel):
    reels: int
    views: int
    reach: int
    likes: int
    comments: int
    shares: int
    saved: int
    engagement_rate: float | None
    skip_rate: float | None
    best_time: BestTimeDto | None
    top: list[ReelMetricsDto]
    bottom: list[ReelMetricsDto]
    date_from: datetime
    date_to: datetime
