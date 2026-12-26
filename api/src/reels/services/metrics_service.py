import uuid
from datetime import datetime, timedelta

from reels.clock_protocol import Clock
from reels.constants.limits import METRICS_SERIES_MAX_POINTS, METRICS_TOP_REELS
from reels.domain.metrics_summary import (
    BestTime,
    ReelPerformance,
    average_skip_rate,
    best_time,
    engagement_rate,
    top_and_bottom,
)
from reels.dtos.metrics import (
    BestTimeDto,
    MetricsOverviewDto,
    ReelMetricsDto,
    ReelMetricsPageDto,
    SnapshotDto,
)
from reels.repositories.metrics_records import PublishedReelRecord, SnapshotRecord
from reels.repositories.unit_of_work import UnitOfWorkFactory
from reels.result import Err, Ok, Result
from reels.services.settings_service import SettingsService


def _performance(record: PublishedReelRecord) -> ReelPerformance | None:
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


def _snapshot(s: SnapshotRecord) -> SnapshotDto:
    return SnapshotDto.model_validate(s.model_dump())


def _best(best: BestTime | None) -> BestTimeDto | None:
    return (
        BestTimeDto(weekday=best.weekday, hour=best.hour, average_views=best.average_views) if best else None
    )


class MetricsService:
    """What the metrics screens show. Instagram's numbers come from stored snapshots; engagement, skip rate,
    best time and rankings are derived here on every read."""

    def __init__(self, uow_factory: UnitOfWorkFactory, clock: Clock, settings: SettingsService) -> None:
        self._uow = uow_factory
        self._clock = clock
        self._settings = settings

    async def _window(
        self, date_from: datetime | None, date_to: datetime | None
    ) -> tuple[datetime, datetime]:
        end = date_to or self._clock.now()
        start = date_from or end - timedelta(days=(await self._settings.current()).metrics_window_days)
        return start, end

    @staticmethod
    def _valid(date_from: datetime, date_to: datetime) -> bool:
        aware = date_from.tzinfo is not None and date_to.tzinfo is not None
        return aware and date_from < date_to

    async def overview(
        self, page_id: uuid.UUID | None, date_from: datetime | None, date_to: datetime | None
    ) -> Result[MetricsOverviewDto]:
        start, end = await self._window(date_from, date_to)
        if not self._valid(start, end):
            return Err("metrics.invalid_range")
        async with self._uow() as uow:
            if page_id is not None and await uow.pages.get(page_id) is None:
                return Err("pages.not_found")
            records, _ = await uow.metrics.published_with_latest(page_id, start, end)
        measured = [(r, p) for r in records if (p := _performance(r)) is not None]
        items = [p for _, p in measured]
        by_id = {p.reel_id: r for r, p in measured}
        top, bottom = top_and_bottom(items, METRICS_TOP_REELS)

        def total(field: str) -> int:
            return sum(getattr(i, field) for i in items)

        def row(p: ReelPerformance) -> ReelMetricsDto:
            return self._reel_dto(by_id[p.reel_id], [])

        return Ok(
            MetricsOverviewDto(
                reels=len(items),
                views=total("views"),
                reach=total("reach"),
                likes=total("likes"),
                comments=total("comments"),
                shares=total("shares"),
                saved=total("saved"),
                engagement_rate=engagement_rate(
                    total("likes"), total("comments"), total("shares"), total("saved"), total("reach")
                ),
                skip_rate=average_skip_rate(items),
                best_time=_best(best_time(items)),
                top=[row(p) for p in top],
                bottom=[row(p) for p in bottom],
                date_from=start,
                date_to=end,
            )
        )

    async def reels(
        self,
        page_id: uuid.UUID | None,
        date_from: datetime | None,
        date_to: datetime | None,
        limit: int,
        offset: int,
    ) -> Result[ReelMetricsPageDto]:
        start, end = await self._window(date_from, date_to)
        if not self._valid(start, end):
            return Err("metrics.invalid_range")
        async with self._uow() as uow:
            if page_id is not None and await uow.pages.get(page_id) is None:
                return Err("pages.not_found")
            records, total = await uow.metrics.published_with_latest(page_id, start, end, limit, offset)
            series = await uow.metrics.series([r.reel_id for r in records], METRICS_SERIES_MAX_POINTS)
        return Ok(
            ReelMetricsPageDto(
                items=[self._reel_dto(r, series.get(r.reel_id, [])) for r in records], total=total
            )
        )

    @staticmethod
    def _reel_dto(record: PublishedReelRecord, series: list[SnapshotRecord]) -> ReelMetricsDto:
        s = record.latest
        return ReelMetricsDto(
            reel_id=record.reel_id,
            page_id=record.page_id,
            title=record.title,
            permalink=record.permalink,
            published_at=record.published_at,
            latest=_snapshot(s) if s else None,
            engagement_rate=engagement_rate(s.likes, s.comments, s.shares, s.saved, s.reach) if s else None,
            series=[_snapshot(p) for p in series],
        )
