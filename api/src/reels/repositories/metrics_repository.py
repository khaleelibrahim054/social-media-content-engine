import uuid
from collections.abc import Sequence
from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import aliased

from reels.db.models.metric_snapshot import MetricSnapshot
from reels.db.models.page import Page
from reels.db.models.reel import Reel
from reels.enums.reel_status import ReelStatus
from reels.repositories.base_repository import BaseRepository
from reels.repositories.metrics_records import PublishedReelRecord, SnapshotRecord


class MetricsRepository(BaseRepository):
    async def add_snapshot(
        self,
        reel_id: uuid.UUID,
        taken_at: datetime,
        views: int,
        reach: int,
        likes: int,
        comments: int,
        shares: int,
        saved: int,
        reels_skip_rate: float | None,
        raw: dict[str, Any],
    ) -> None:
        now = self._clock.now()
        self._session.add(
            MetricSnapshot(
                reel_id=reel_id,
                taken_at=taken_at,
                views=views,
                reach=reach,
                likes=likes,
                comments=comments,
                shares=shares,
                saved=saved,
                reels_skip_rate=reels_skip_rate,
                raw=raw,
                created_at=now,
                updated_at=now,
            )
        )
        await self._session.flush()

    async def last_taken_at(self, reel_id: uuid.UUID) -> datetime | None:
        return await self._session.scalar(
            select(func.max(MetricSnapshot.taken_at)).where(
                MetricSnapshot.reel_id == reel_id, MetricSnapshot.deleted_at.is_(None)
            )
        )

    async def count(self, reel_id: uuid.UUID) -> int:
        total = await self._session.scalar(
            select(func.count()).select_from(MetricSnapshot).where(MetricSnapshot.reel_id == reel_id)
        )
        return int(total or 0)

    async def published_with_latest(
        self,
        page_id: uuid.UUID | None,
        published_from: datetime,
        published_to: datetime,
        limit: int | None = None,
        offset: int = 0,
    ) -> tuple[list[PublishedReelRecord], int]:
        newest = (
            select(MetricSnapshot.reel_id, func.max(MetricSnapshot.taken_at).label("taken_at"))
            .where(MetricSnapshot.deleted_at.is_(None))
            .group_by(MetricSnapshot.reel_id)
            .subquery()
        )
        conditions = [
            Reel.status == ReelStatus.PUBLISHED,
            Reel.deleted_at.is_(None),
            Reel.published_at >= published_from,
            Reel.published_at < published_to,
        ]
        if page_id is not None:
            conditions.append(Reel.page_id == page_id)
        total = await self._session.scalar(select(func.count()).select_from(Reel).where(*conditions))
        query = (
            select(Reel, Page.timezone, MetricSnapshot)
            .join(Page, Page.id == Reel.page_id)
            .outerjoin(newest, newest.c.reel_id == Reel.id)
            .outerjoin(
                MetricSnapshot,
                (MetricSnapshot.reel_id == newest.c.reel_id) & (MetricSnapshot.taken_at == newest.c.taken_at),
            )
            .where(*conditions)
            .order_by(Reel.published_at.desc(), Reel.id)
            .offset(offset)
        )
        if limit is not None:
            query = query.limit(limit)
        rows = (await self._session.execute(query)).all()
        records = [
            PublishedReelRecord(
                reel_id=reel.id,
                page_id=reel.page_id,
                title=reel.title,
                permalink=reel.permalink,
                published_at=reel.published_at,
                timezone=timezone,
                brief=reel.brief,
                latest=_snapshot(snapshot) if snapshot else None,
            )
            for reel, timezone, snapshot in rows
            if reel.published_at is not None
        ]
        return records, int(total or 0)

    async def series(
        self, reel_ids: Sequence[uuid.UUID], per_reel: int
    ) -> dict[uuid.UUID, list[SnapshotRecord]]:
        """The newest `per_reel` snapshots of each reel, oldest first."""
        if not reel_ids:
            return {}
        ranked = (
            select(
                MetricSnapshot,
                func.row_number()
                .over(partition_by=MetricSnapshot.reel_id, order_by=MetricSnapshot.taken_at.desc())
                .label("rank"),
            )
            .where(MetricSnapshot.reel_id.in_(reel_ids), MetricSnapshot.deleted_at.is_(None))
            .subquery()
        )
        entity = aliased(MetricSnapshot, ranked)
        rows = await self._session.scalars(
            select(entity).where(ranked.c.rank <= per_reel).order_by(entity.reel_id, entity.taken_at)
        )
        out: dict[uuid.UUID, list[SnapshotRecord]] = {}
        for row in rows:
            out.setdefault(row.reel_id, []).append(_snapshot(row))
        return out


def _snapshot(s: MetricSnapshot) -> SnapshotRecord:
    return SnapshotRecord(
        taken_at=s.taken_at,
        views=s.views,
        reach=s.reach,
        likes=s.likes,
        comments=s.comments,
        shares=s.shares,
        saved=s.saved,
        reels_skip_rate=s.reels_skip_rate,
    )
