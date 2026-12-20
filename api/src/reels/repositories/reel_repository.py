import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import select

from reels.db.models.feedback import Feedback
from reels.db.models.reel import Reel
from reels.db.models.reel_version import ReelVersion
from reels.dtos.base import CamelModel
from reels.enums.feedback_source import FeedbackSource
from reels.enums.reel_status import ReelStatus
from reels.repositories.base_repository import BaseRepository


class ReelRecord(CamelModel):
    id: uuid.UUID
    page_id: uuid.UUID
    title: str
    status: ReelStatus
    scheduled_at: datetime
    current_version: int
    approved_version: int | None
    last_error: str | None


class ReelRepository(BaseRepository):
    async def add(
        self,
        page_id: uuid.UUID,
        plan_item_id: uuid.UUID | None,
        title: str,
        brief: dict[str, Any],
        status: ReelStatus,
        scheduled_at: datetime,
        current_version: int,
        approved_version: int | None,
        approved_by: uuid.UUID | None,
        last_error: str | None,
    ) -> uuid.UUID:
        now = self._clock.now()
        reel = Reel(
            page_id=page_id,
            plan_item_id=plan_item_id,
            title=title,
            brief=brief,
            status=status,
            scheduled_at=scheduled_at,
            current_version=current_version,
            approved_version=approved_version,
            approved_by=approved_by,
            approved_at=now if approved_version is not None else None,
            last_error=last_error,
            last_error_at=now if last_error else None,
            created_at=now,
            updated_at=now,
        )
        self._session.add(reel)
        await self._session.flush()
        return reel.id

    async def add_version(
        self, reel_id: uuid.UUID, version: int, script: dict[str, Any], caption: str, hashtags: list[str]
    ) -> None:
        now = self._clock.now()
        self._session.add(
            ReelVersion(
                reel_id=reel_id,
                version=version,
                script=script,
                caption=caption,
                hashtags=hashtags,
                created_at=now,
                updated_at=now,
            )
        )
        await self._session.flush()

    async def add_feedback(
        self, reel_id: uuid.UUID, version: int, user_id: uuid.UUID | None, comment: str
    ) -> None:
        now = self._clock.now()
        self._session.add(
            Feedback(
                reel_id=reel_id,
                version=version,
                user_id=user_id,
                source=FeedbackSource.DASHBOARD,
                comment=comment,
                created_at=now,
                updated_at=now,
            )
        )
        await self._session.flush()

    async def for_page(self, page_id: uuid.UUID) -> list[ReelRecord]:
        rows = await self._session.scalars(
            select(Reel).where(Reel.page_id == page_id, Reel.deleted_at.is_(None)).order_by(Reel.scheduled_at)
        )
        return [
            ReelRecord(
                id=r.id,
                page_id=r.page_id,
                title=r.title,
                status=r.status,
                scheduled_at=r.scheduled_at,
                current_version=r.current_version,
                approved_version=r.approved_version,
                last_error=r.last_error,
            )
            for r in rows
        ]
