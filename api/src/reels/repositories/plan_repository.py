import uuid
from datetime import datetime

from sqlalchemy import select

from reels.db.models.plan_item import PlanItem
from reels.dtos.base import CamelModel
from reels.enums.plan_item_source import PlanItemSource
from reels.repositories.base_repository import BaseRepository


class PlanItemRecord(CamelModel):
    id: uuid.UUID
    title: str
    length_sec: int
    scheduled_at: datetime | None
    source: PlanItemSource
    used: bool


class PlanRepository(BaseRepository):
    async def add(
        self,
        page_id: uuid.UUID,
        title: str,
        goal: str,
        hook: str,
        length_sec: int,
        topic: str,
        scheduled_at: datetime | None,
        source: PlanItemSource,
        used: bool,
    ) -> uuid.UUID:
        now = self._clock.now()
        item = PlanItem(
            page_id=page_id,
            title=title,
            goal=goal,
            hook=hook,
            length_sec=length_sec,
            topic=topic,
            scheduled_at=scheduled_at,
            source=source,
            used=used,
            created_at=now,
            updated_at=now,
        )
        self._session.add(item)
        await self._session.flush()
        return item.id

    async def for_page(self, page_id: uuid.UUID) -> list[PlanItemRecord]:
        rows = await self._session.scalars(
            select(PlanItem)
            .where(PlanItem.page_id == page_id, PlanItem.deleted_at.is_(None))
            .order_by(PlanItem.created_at)
        )
        return [
            PlanItemRecord(
                id=i.id,
                title=i.title,
                length_sec=i.length_sec,
                scheduled_at=i.scheduled_at,
                source=i.source,
                used=i.used,
            )
            for i in rows
        ]
