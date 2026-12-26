from reels.domain.metrics_summary import ReelPerformance
from reels.repositories.metrics_records import PublishedReelRecord


def performance_of(record: PublishedReelRecord) -> ReelPerformance | None:
    s = record.latest
    if s is None:
        return None
    return ReelPerformance(
        reel_id=str(record.reel_id),
        published_at=record.published_at,
        timezone=record.timezone,
        views=s.views,
        reach=s.reach,
        likes=s.likes,
        comments=s.comments,
        shares=s.shares,
        saved=s.saved,
        reels_skip_rate=s.reels_skip_rate,
    )
