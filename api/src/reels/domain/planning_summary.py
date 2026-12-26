"""The JSON the planning agent reads (spec §12): derived from stored metrics, feedback and reel history."""

from collections.abc import Sequence
from typing import Any

from reels.domain.metrics_summary import (
    ReelPerformance,
    average_skip_rate,
    best_time,
    engagement_rate,
    top_and_bottom,
)


def _reel_line(performance: ReelPerformance, brief: dict[str, Any], title: str) -> dict[str, Any]:
    return {
        "title": title,
        "hook": brief.get("hook", ""),
        "topic": brief.get("topic", ""),
        "length_sec": brief.get("length_sec"),
        "views": performance.views,
        "reach": performance.reach,
        "engagement_rate": engagement_rate(
            performance.likes, performance.comments, performance.shares, performance.saved, performance.reach
        ),
        "skip_rate": performance.reels_skip_rate,
    }


def metrics_summary(
    measured: Sequence[tuple[ReelPerformance, str, dict[str, Any]]], count: int
) -> dict[str, Any]:
    """Top and bottom reels by views (with hook/topic), the average skip rate and the best weekday/hour."""
    items = [performance for performance, _, _ in measured]
    by_id = {performance.reel_id: (title, brief) for performance, title, brief in measured}
    top, bottom = top_and_bottom(items, count)
    best = best_time(items)
    return {
        "reels": len(items),
        "average_skip_rate": average_skip_rate(items),
        "top": [_reel_line(p, by_id[p.reel_id][1], by_id[p.reel_id][0]) for p in top],
        "bottom": [_reel_line(p, by_id[p.reel_id][1], by_id[p.reel_id][0]) for p in bottom],
        "highest_skip_rate": [
            _reel_line(p, by_id[p.reel_id][1], by_id[p.reel_id][0])
            for p in sorted(
                (i for i in items if i.reels_skip_rate is not None),
                key=lambda i: (-(i.reels_skip_rate or 0), i.reel_id),
            )[:count]
        ],
        "best_slots": [{"weekday": best.weekday, "hour": best.hour, "average_views": best.average_views}]
        if best
        else [],
    }


def history_lines(history: Sequence[tuple[str, dict[str, Any]]]) -> list[dict[str, str]]:
    return [{"title": title, "hook": str(brief.get("hook", ""))} for title, brief in history]
