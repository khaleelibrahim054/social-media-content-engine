import uuid
from datetime import datetime, time
from typing import Any

from sqlalchemy import select, update

from reels.db.models.page import Page
from reels.db.models.posting_slot import PostingSlot
from reels.dtos.base import CamelModel
from reels.repositories.base_repository import BaseRepository


class PageRecord(CamelModel):
    id: uuid.UUID
    name: str
    slug: str
    timezone: str
    profile: dict[str, Any]
    ig_user_id: str | None
    ig_access_token_cipher: str | None
    ig_token_expires_at: datetime | None
    telegram_chat_id: int | None
    active: bool
    created_at: datetime


class SlotRecord(CamelModel):
    id: uuid.UUID
    page_id: uuid.UUID
    weekday: int
    local_time: time
    active: bool


def _page(p: Page) -> PageRecord:
    return PageRecord(
        id=p.id,
        name=p.name,
        slug=p.slug,
        timezone=p.timezone,
        profile=p.profile,
        ig_user_id=p.ig_user_id,
        ig_access_token_cipher=p.ig_access_token,
        ig_token_expires_at=p.ig_token_expires_at,
        telegram_chat_id=p.telegram_chat_id,
        active=p.active,
        created_at=p.created_at,
    )


def _slot(s: PostingSlot) -> SlotRecord:
    return SlotRecord(id=s.id, page_id=s.page_id, weekday=s.weekday, local_time=s.local_time, active=s.active)


class PageRepository(BaseRepository):
    async def get(self, page_id: uuid.UUID) -> PageRecord | None:
        page = await self._session.scalar(select(Page).where(Page.id == page_id, Page.deleted_at.is_(None)))
        return _page(page) if page else None

    async def get_by_slug(self, slug: str) -> PageRecord | None:
        page = await self._session.scalar(select(Page).where(Page.slug == slug, Page.deleted_at.is_(None)))
        return _page(page) if page else None

    async def slug_taken(self, slug: str, excluding: uuid.UUID | None = None) -> bool:
        # Soft-deleted pages keep their slug (the column is unique), so they count as taken.
        found = await self._session.scalar(select(Page.id).where(Page.slug == slug))
        return found is not None and found != excluding

    async def all_pages(self, active_only: bool = False) -> list[PageRecord]:
        statement = select(Page).where(Page.deleted_at.is_(None)).order_by(Page.name)
        if active_only:
            statement = statement.where(Page.active.is_(True))
        return [_page(p) for p in await self._session.scalars(statement)]

    async def with_token_expiring_before(self, cutoff: datetime) -> list[PageRecord]:
        rows = await self._session.scalars(
            select(Page).where(
                Page.deleted_at.is_(None),
                Page.active.is_(True),
                Page.ig_access_token.is_not(None),
                Page.ig_token_expires_at <= cutoff,
            )
        )
        return [_page(p) for p in rows]

    async def add(self, name: str, slug: str, timezone: str, profile: dict[str, Any]) -> uuid.UUID:
        now = self._clock.now()
        page = Page(name=name, slug=slug, timezone=timezone, profile=profile, created_at=now, updated_at=now)
        self._session.add(page)
        await self._session.flush()
        return page.id

    async def update(self, page_id: uuid.UUID, **values: object) -> None:
        await self._session.execute(
            update(Page).where(Page.id == page_id).values(updated_at=self._clock.now(), **values)
        )

    async def soft_delete(self, page_id: uuid.UUID) -> None:
        await self.update(page_id, deleted_at=self._clock.now())

    # slots
    async def slots(self, page_id: uuid.UUID, active_only: bool = False) -> list[SlotRecord]:
        statement = (
            select(PostingSlot)
            .where(PostingSlot.page_id == page_id, PostingSlot.deleted_at.is_(None))
            .order_by(PostingSlot.weekday, PostingSlot.local_time)
        )
        if active_only:
            statement = statement.where(PostingSlot.active.is_(True))
        return [_slot(s) for s in await self._session.scalars(statement)]

    async def get_slot(self, page_id: uuid.UUID, slot_id: uuid.UUID) -> SlotRecord | None:
        slot = await self._session.scalar(
            select(PostingSlot).where(
                PostingSlot.id == slot_id, PostingSlot.page_id == page_id, PostingSlot.deleted_at.is_(None)
            )
        )
        return _slot(slot) if slot else None

    async def slot_exists(
        self, page_id: uuid.UUID, weekday: int, local_time: time, excluding: uuid.UUID | None = None
    ) -> bool:
        # Soft-deleted slots still hold the unique (page, weekday, time) triple, so revive instead of insert.
        found = await self._session.scalar(
            select(PostingSlot.id).where(
                PostingSlot.page_id == page_id,
                PostingSlot.weekday == weekday,
                PostingSlot.local_time == local_time,
                PostingSlot.deleted_at.is_(None),
            )
        )
        return found is not None and found != excluding

    async def add_slot(
        self, page_id: uuid.UUID, weekday: int, local_time: time, active: bool = True
    ) -> uuid.UUID:
        now = self._clock.now()
        revived = await self._session.scalar(
            select(PostingSlot).where(
                PostingSlot.page_id == page_id,
                PostingSlot.weekday == weekday,
                PostingSlot.local_time == local_time,
            )
        )
        if revived is not None:
            revived.deleted_at = None
            revived.active = active
            revived.updated_at = now
            await self._session.flush()
            return revived.id
        slot = PostingSlot(
            page_id=page_id,
            weekday=weekday,
            local_time=local_time,
            active=active,
            created_at=now,
            updated_at=now,
        )
        self._session.add(slot)
        await self._session.flush()
        return slot.id

    async def update_slot(self, slot_id: uuid.UUID, weekday: int, local_time: time, active: bool) -> None:
        await self._session.execute(
            update(PostingSlot)
            .where(PostingSlot.id == slot_id)
            .values(updated_at=self._clock.now(), weekday=weekday, local_time=local_time, active=active)
        )

    async def soft_delete_slot(self, slot_id: uuid.UUID) -> None:
        await self._session.execute(
            update(PostingSlot)
            .where(PostingSlot.id == slot_id)
            .values(updated_at=self._clock.now(), deleted_at=self._clock.now())
        )

    async def count_slots(self, page_id: uuid.UUID) -> int:
        return len(await self.slots(page_id))
