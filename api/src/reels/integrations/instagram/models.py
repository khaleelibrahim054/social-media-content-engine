from dataclasses import dataclass
from enum import StrEnum
from typing import Any


class ContainerStatus(StrEnum):
    IN_PROGRESS = "IN_PROGRESS"
    FINISHED = "FINISHED"
    ERROR = "ERROR"
    EXPIRED = "EXPIRED"
    PUBLISHED = "PUBLISHED"


@dataclass(frozen=True)
class MediaInsights:
    views: int
    reach: int
    likes: int
    comments: int
    shares: int
    saved: int
    reels_skip_rate: float | None
    raw: dict[str, Any]


@dataclass(frozen=True)
class RefreshedToken:
    access_token: str
    expires_in_sec: int
