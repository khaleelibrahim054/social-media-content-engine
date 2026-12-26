"""Derived metrics — computed from stored Instagram snapshots, never stored themselves (CLAUDE.md)."""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo


@dataclass(frozen=True)
class ReelPerformance:
    """One published reel with its latest snapshot (the numbers Instagram reported)."""

    reel_id: str
    published_at: datetime
    timezone: str
    views: int
    reach: int
    likes: int
    comments: int
    shares: int
    saved: int
    reels_skip_rate: float | None


@dataclass(frozen=True)
class BestTime:
    weekday: int  # 0 = Monday, in the page's timezone
    hour: int
    average_views: float


def engagement_rate(likes: int, comments: int, shares: int, saved: int, reach: int) -> float | None:
    """Interactions per person reached; None while nothing has been reached."""
    return round((likes + comments + shares + saved) / reach, 4) if reach > 0 else None


def average_skip_rate(items: Sequence[ReelPerformance]) -> float | None:
    """Skip rate averaged over reels, weighted by views (a busy reel counts for more)."""
    known = [(i.reels_skip_rate, i.views) for i in items if i.reels_skip_rate is not None]
    total = sum(views for _, views in known)
    if not known:
        return None
    if total == 0:
        return round(sum(rate for rate, _ in known) / len(known), 4)
    return round(sum(rate * views for rate, views in known) / total, 4)


def best_time(items: Sequence[ReelPerformance]) -> BestTime | None:
    """The weekday and hour (page-local) whose reels got the most views on average."""
    buckets: dict[tuple[int, int], list[int]] = defaultdict(list)
    for item in items:
        local = item.published_at.astimezone(ZoneInfo(item.timezone))
        buckets[(local.weekday(), local.hour)].append(item.views)
    if not buckets:
        return None
    (weekday, hour), views = max(
        buckets.items(), key=lambda entry: (sum(entry[1]) / len(entry[1]), -entry[0][0], -entry[0][1])
    )
    return BestTime(weekday, hour, round(sum(views) / len(views), 1))


def top_and_bottom(
    items: Sequence[ReelPerformance], count: int
) -> tuple[list[ReelPerformance], list[ReelPerformance]]:
    """Best and worst reels by views. With few reels the two lists never overlap."""
    ranked = sorted(items, key=lambda i: (-i.views, i.reel_id))
    top = ranked[:count]
    rest = ranked[len(top) :]
    bottom = list(reversed(rest[-count:]))
    return top, bottom
