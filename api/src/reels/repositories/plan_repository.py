import uuid
from datetime import datetime

from sqlalchemy import select, update

from reels.db.models.plan_item import PlanItem
from reels.dtos.base import CamelModel
from reels.enums.plan_item_source import PlanItemSource
from reels.repositories.base_repository import BaseRepository


class PlanItemRecord(CamelModel):
    id: uuid.UUID
    page_id: uuid.UUID
    title: str
    goal: str
    hook: str
    topic: str
    length_sec: int
    scheduled_at: datetime | None
    source: PlanItemSource
    used: bool


def _record(i: PlanItem) -> PlanItemRecord:
    return PlanItemRecord(
        id=i.id,
        page_id=i.page_id,
        title=i.title,
        goal=i.goal,
        hook=i.hook,
        topic=i.topic,
        length_sec=i.length_sec,
        scheduled_at=i.scheduled_at,
        source=i.source,
        used=i.used,
    )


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

    async def get(self, item_id: uuid.UUID) -> PlanItemRecord | None:
        item = await self._session.scalar(
            select(PlanItem).where(PlanItem.id == item_id, PlanItem.deleted_at.is_(None))
        )
        return _record(item) if item else None

    async def for_page(self, page_id: uuid.UUID) -> list[PlanItemRecord]:
        rows = await self._session.scalars(
            select(PlanItem)
            .where(PlanItem.page_id == page_id, PlanItem.deleted_at.is_(None))
            .order_by(PlanItem.used, PlanItem.scheduled_at.asc().nulls_last(), PlanItem.created_at)
        )
        return [_record(i) for i in rows]

    async def unused_for_page(self, page_id: uuid.UUID) -> list[PlanItemRecord]:
        rows = await self._session.scalars(
            select(PlanItem)
            .where(PlanItem.page_id == page_id, PlanItem.used.is_(False), PlanItem.deleted_at.is_(None))
            .order_by(PlanItem.scheduled_at.asc().nulls_last(), PlanItem.created_at)
        )
        return [_record(i) for i in rows]

    async def update(self, item_id: uuid.UUID, **values: object) -> None:
        await self._session.execute(
            update(PlanItem).where(PlanItem.id == item_id).values(updated_at=self._clock.now(), **values)
        )

    async def soft_delete(self, item_id: uuid.UUID) -> None:
        await self.update(item_id, deleted_at=self._clock.now())
