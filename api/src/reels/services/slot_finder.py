import uuid
from datetime import UTC, datetime

from reels.domain.reel_workflow import SLOT_HOLDING
from reels.domain.slots import SlotSpec, next_free_slot
from reels.repositories.page_repository import PageRecord
from reels.repositories.unit_of_work import UnitOfWork


class SlotFinder:
    """The next posting slot of a page that no other active reel holds."""

    def __init__(self, search_days: int) -> None:
        self._search_days = search_days

    async def next_free(
        self,
        uow: UnitOfWork,
        page: PageRecord,
        after: datetime,
        excluding: uuid.UUID | None = None,
        also_taken: list[datetime] | None = None,
    ) -> datetime | None:
        slots = [SlotSpec(s.weekday, s.local_time) for s in await uow.pages.slots(page.id, active_only=True)]
        taken = await uow.reels.scheduled_times(page.id, SLOT_HOLDING, excluding)
        return next_free_slot(slots, page.timezone, after, [*taken, *(also_taken or [])], self._search_days)

    async def is_taken(
        self, uow: UnitOfWork, page_id: uuid.UUID, moment: datetime, excluding: uuid.UUID | None = None
    ) -> bool:
        taken = await uow.reels.scheduled_times(page_id, SLOT_HOLDING, excluding)
        return moment.astimezone(UTC) in {t.astimezone(UTC) for t in taken}
