from datetime import UTC, datetime, timedelta

import pytest

from reels.domain.http_range import parse_range
from reels.domain.media_token import sign_media_key, verify_media_token
from reels.domain.metrics_summary import (
    ReelPerformance,
    average_skip_rate,
    best_time,
    engagement_rate,
    top_and_bottom,
)

NOW = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def test_token_roundtrip_expiry_and_tampering() -> None:
    token = sign_media_key("a/b.mp4", NOW + timedelta(hours=1), "s")
    assert verify_media_token(token, NOW, "s") == "a/b.mp4"
    assert verify_media_token(token, NOW + timedelta(hours=1), "s") is None
    assert verify_media_token(token, NOW, "other-secret") is None
    body, mac = token.split(".")
    other = sign_media_key("c.mp4", NOW + timedelta(hours=1), "s").split(".")[0]
    assert verify_media_token(f"{other}.{mac}", NOW, "s") is None
    for junk in ("", "x", "x.y", f"{body}.", ".abc", f"{body}.{mac}extra"):
        assert verify_media_token(junk, NOW, "s") is None
    assert verify_media_token(token, NOW, "") is None


def test_range_parsing() -> None:
    assert parse_range(None, 100) is None
    assert parse_range("bytes=0-9", 100) == (0, 9)
    assert parse_range("bytes=90-", 100) == (90, 99)
    assert parse_range("bytes=50-500", 100) == (50, 99)
    assert parse_range("bytes=-10", 100) == (90, 99)
    assert parse_range("bytes=-500", 100) == (0, 99)
    assert parse_range("items=1-2", 100) is None
    assert parse_range("bytes=0-1,5-6", 100) is None
    for bad in ("bytes=100-", "bytes=9-3", "bytes=-0"):
        with pytest.raises(ValueError):
            parse_range(bad, 100)


def perf(
    reel_id: str, views: int, at: datetime, skip: float | None = None, tz: str = "Asia/Kolkata", **kw: int
) -> ReelPerformance:
    return ReelPerformance(reel_id, at, tz, views, kw.get("reach", views), kw.get("likes", 0), 0, 0, 0, skip)


def test_engagement_is_interactions_per_reach_and_none_without_reach() -> None:
    assert engagement_rate(10, 2, 3, 5, 200) == 0.1
    assert engagement_rate(1, 1, 1, 1, 0) is None


def test_skip_rate_is_weighted_by_views() -> None:
    items = [perf("a", 900, NOW, 0.2), perf("b", 100, NOW, 0.8), perf("c", 50, NOW, None)]
    assert average_skip_rate(items) == 0.26
    assert average_skip_rate([perf("c", 5, NOW)]) is None
    assert average_skip_rate([perf("z", 0, NOW, 0.2), perf("y", 0, NOW, 0.4)]) == 0.3


def test_best_time_uses_the_page_timezone() -> None:
    mon_evening_utc = datetime(2026, 1, 5, 14, 0, tzinfo=UTC)  # Monday 19:30 IST
    sun_night_utc = datetime(2026, 1, 4, 20, 0, tzinfo=UTC)  # Monday 01:30 IST
    got = best_time([perf("a", 1000, mon_evening_utc), perf("b", 100, sun_night_utc)])
    assert got is not None and (got.weekday, got.hour, got.average_views) == (0, 19, 1000.0)
    assert best_time([]) is None


def test_best_time_averages_within_a_slot() -> None:
    a, b = NOW, NOW + timedelta(days=7)
    got = best_time([perf("a", 100, a), perf("b", 300, b), perf("c", 150, NOW + timedelta(days=1))])
    assert got is not None and got.average_views == 200.0


def test_top_and_bottom_never_overlap() -> None:
    items = [perf(str(i), i * 10, NOW) for i in range(1, 8)]
    top, bottom = top_and_bottom(items, 5)
    assert [i.views for i in top] == [70, 60, 50, 40, 30]
    assert [i.views for i in bottom] == [10, 20]
    assert not {i.reel_id for i in top} & {i.reel_id for i in bottom}
    assert top_and_bottom([], 5) == ([], [])
