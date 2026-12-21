import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import func, select

from reels.db.models.metric_snapshot import MetricSnapshot
from reels.repositories.base_repository import BaseRepository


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
