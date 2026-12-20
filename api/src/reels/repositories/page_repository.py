import uuid
from datetime import time
from typing import Any

from sqlalchemy import select

from reels.db.models.page import Page
from reels.db.models.posting_slot import PostingSlot
from reels.dtos.base import CamelModel
from reels.repositories.base_repository import BaseRepository


class PageRecord(CamelModel):
    id: uuid.UUID
    name: str
    slug: str
    timezone: str


class PageRepository(BaseRepository):
    async def get_by_slug(self, slug: str) -> PageRecord | None:
        page = await self._session.scalar(select(Page).where(Page.slug == slug, Page.deleted_at.is_(None)))
        if page is None:
            return None
        return PageRecord(id=page.id, name=page.name, slug=page.slug, timezone=page.timezone)

    async def add(self, name: str, slug: str, timezone: str, profile: dict[str, Any]) -> uuid.UUID:
        now = self._clock.now()
        page = Page(name=name, slug=slug, timezone=timezone, profile=profile, created_at=now, updated_at=now)
        self._session.add(page)
        await self._session.flush()
        return page.id

    async def add_slot(self, page_id: uuid.UUID, weekday: int, local_time: time) -> uuid.UUID:
        now = self._clock.now()
        slot = PostingSlot(
            page_id=page_id, weekday=weekday, local_time=local_time, created_at=now, updated_at=now
        )
        self._session.add(slot)
        await self._session.flush()
        return slot.id

    async def count_slots(self, page_id: uuid.UUID) -> int:
        rows = await self._session.scalars(
            select(PostingSlot.id).where(PostingSlot.page_id == page_id, PostingSlot.deleted_at.is_(None))
        )
        return len(list(rows))
