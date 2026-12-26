import uuid
from collections.abc import Collection
from datetime import datetime
from typing import Any

from sqlalchemy import func, select, update

from reels.db.models.feedback import Feedback
from reels.db.models.reel import Reel
from reels.db.models.reel_version import ReelVersion
from reels.dtos.base import CamelModel
from reels.dtos.generation import GeneratedMedia
from reels.dtos.reel import FeedbackDto, ReelFilter, ReelVersionDto
from reels.enums.feedback_source import FeedbackSource
from reels.enums.reel_status import ReelStatus
from reels.repositories.base_repository import BaseRepository


class ReelRecord(CamelModel):
    id: uuid.UUID
    page_id: uuid.UUID
    plan_item_id: uuid.UUID | None
    title: str
    brief: dict[str, Any]
    status: ReelStatus
    scheduled_at: datetime
    current_version: int
    approved_version: int | None
    approved_by: uuid.UUID | None
    approved_at: datetime | None
    reminder_sent_at: datetime | None
    ig_container_id: str | None
    ig_media_id: str | None
    permalink: str | None
    published_at: datetime | None
    publish_key: str | None
    last_error: str | None
    last_error_at: datetime | None
    created_at: datetime


def _record(r: Reel) -> ReelRecord:
    return ReelRecord(
        id=r.id,
        page_id=r.page_id,
        plan_item_id=r.plan_item_id,
        title=r.title,
        brief=r.brief,
        status=r.status,
        scheduled_at=r.scheduled_at,
        current_version=r.current_version,
        approved_version=r.approved_version,
        approved_by=r.approved_by,
        approved_at=r.approved_at,
        reminder_sent_at=r.reminder_sent_at,
        ig_container_id=r.ig_container_id,
        ig_media_id=r.ig_media_id,
        permalink=r.permalink,
        published_at=r.published_at,
        publish_key=r.publish_key,
        last_error=r.last_error,
        last_error_at=r.last_error_at,
        created_at=r.created_at,
    )


def _version(v: ReelVersion) -> ReelVersionDto:
    return ReelVersionDto(
        version=v.version,
        script=v.script,
        caption=v.caption,
        hashtags=v.hashtags,
        durations=v.durations,
        check_problems=v.check_problems,
        video_key=v.video_key,
        preview_key=v.preview_key,
        thumbnail_key=v.thumbnail_key,
        size_bytes=v.size_bytes,
        duration_sec=v.duration_sec,
        changes_summary=v.changes_summary,
        generation_log_key=v.generation_log_key,
        created_by=v.created_by,
        created_at=v.created_at,
    )


def _feedback(f: Feedback) -> FeedbackDto:
    return FeedbackDto(
        id=f.id,
        version=f.version,
        user_id=f.user_id,
        source=f.source,
        comment=f.comment,
        applied_in_version=f.applied_in_version,
        created_at=f.created_at,
    )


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

    async def get(self, reel_id: uuid.UUID, lock: bool = False) -> ReelRecord | None:
        """`lock=True` takes a row lock (`FOR UPDATE`) held until the unit of work ends — the publish gate
        and every status change read the reel this way so two writers cannot both pass a guard."""
        statement = select(Reel).where(Reel.id == reel_id, Reel.deleted_at.is_(None))
        if lock:
            statement = statement.with_for_update()
        reel = await self._session.scalar(statement)
        return _record(reel) if reel else None

    async def update(self, reel_id: uuid.UUID, **values: object) -> None:
        await self._session.execute(
            update(Reel).where(Reel.id == reel_id).values(updated_at=self._clock.now(), **values)
        )

    async def search(self, f: ReelFilter) -> tuple[list[ReelRecord], int]:
        conditions = [Reel.deleted_at.is_(None)]
        if f.page_id:
            conditions.append(Reel.page_id == f.page_id)
        if f.status:
            conditions.append(Reel.status == f.status)
        if f.date_from:
            conditions.append(Reel.scheduled_at >= f.date_from)
        if f.date_to:
            conditions.append(Reel.scheduled_at <= f.date_to)
        total = await self._session.scalar(select(func.count()).select_from(Reel).where(*conditions))
        order = Reel.scheduled_at.desc() if f.descending else Reel.scheduled_at.asc()
        rows = await self._session.scalars(
            select(Reel).where(*conditions).order_by(order, Reel.id).limit(f.limit).offset(f.offset)
        )
        return [_record(r) for r in rows], int(total or 0)

    async def for_page(self, page_id: uuid.UUID) -> list[ReelRecord]:
        rows = await self._session.scalars(
            select(Reel).where(Reel.page_id == page_id, Reel.deleted_at.is_(None)).order_by(Reel.scheduled_at)
        )
        return [_record(r) for r in rows]

    async def scheduled_times(
        self, page_id: uuid.UUID, statuses: Collection[ReelStatus], excluding: uuid.UUID | None = None
    ) -> list[datetime]:
        """Slots held by the page's reels in `statuses` (optionally ignoring one reel)."""
        statement = select(Reel.scheduled_at).where(
            Reel.page_id == page_id, Reel.status.in_(statuses), Reel.deleted_at.is_(None)
        )
        if excluding:
            statement = statement.where(Reel.id != excluding)
        return list(await self._session.scalars(statement))

    async def in_status_scheduled_before(
        self, statuses: Collection[ReelStatus], cutoff: datetime
    ) -> list[ReelRecord]:
        rows = await self._session.scalars(
            select(Reel)
            .where(Reel.status.in_(statuses), Reel.scheduled_at <= cutoff, Reel.deleted_at.is_(None))
            .order_by(Reel.scheduled_at)
        )
        return [_record(r) for r in rows]

    async def with_statuses(self, statuses: Collection[ReelStatus], limit: int) -> list[ReelRecord]:
        """Reels in any of `statuses`, soonest slot first."""
        rows = await self._session.scalars(
            select(Reel)
            .where(Reel.status.in_(statuses), Reel.deleted_at.is_(None))
            .order_by(Reel.scheduled_at, Reel.id)
            .limit(limit)
        )
        return [_record(r) for r in rows]

    async def published_since(self, since: datetime) -> list[ReelRecord]:
        rows = await self._session.scalars(
            select(Reel).where(
                Reel.status == ReelStatus.PUBLISHED, Reel.published_at >= since, Reel.deleted_at.is_(None)
            )
        )
        return [_record(r) for r in rows]

    async def count_ahead(self, page_id: uuid.UUID, statuses: Collection[ReelStatus], after: datetime) -> int:
        total = await self._session.scalar(
            select(func.count())
            .select_from(Reel)
            .where(
                Reel.page_id == page_id,
                Reel.status.in_(statuses),
                Reel.scheduled_at > after,
                Reel.deleted_at.is_(None),
            )
        )
        return int(total or 0)

    async def with_status_for_page(self, page_id: uuid.UUID, statuses: Collection[ReelStatus]) -> int:
        total = await self._session.scalar(
            select(func.count())
            .select_from(Reel)
            .where(Reel.page_id == page_id, Reel.status.in_(statuses), Reel.deleted_at.is_(None))
        )
        return int(total or 0)

    async def recent_history(self, page_id: uuid.UUID, limit: int) -> list[tuple[str, dict[str, Any]]]:
        """Title and brief of the page's newest reels, newest first."""
        rows = await self._session.execute(
            select(Reel.title, Reel.brief)
            .where(Reel.page_id == page_id, Reel.deleted_at.is_(None))
            .order_by(Reel.created_at.desc(), Reel.id)
            .limit(limit)
        )
        return [(title, brief) for title, brief in rows]

    async def feedback_since(self, page_id: uuid.UUID, since: datetime) -> list[tuple[str, FeedbackSource]]:
        """Owner comments on the page's reels since a moment, oldest first."""
        rows = await self._session.execute(
            select(Feedback.comment, Feedback.source)
            .join(Reel, Reel.id == Feedback.reel_id)
            .where(Reel.page_id == page_id, Feedback.created_at >= since, Feedback.deleted_at.is_(None))
            .order_by(Feedback.created_at, Feedback.id)
        )
        return [(comment, source) for comment, source in rows]

    async def published_before(self, cutoff: datetime) -> list[ReelRecord]:
        rows = await self._session.scalars(
            select(Reel).where(
                Reel.status == ReelStatus.PUBLISHED, Reel.published_at < cutoff, Reel.deleted_at.is_(None)
            )
        )
        return [_record(r) for r in rows]

    # versions
    async def add_version(
        self,
        reel_id: uuid.UUID,
        version: int,
        script: dict[str, Any],
        caption: str,
        hashtags: list[str],
        created_by: uuid.UUID | None = None,
        changes_summary: str | None = None,
        media: GeneratedMedia | None = None,
    ) -> None:
        now = self._clock.now()
        media = media or GeneratedMedia()
        self._session.add(
            ReelVersion(
                reel_id=reel_id,
                version=version,
                script=script,
                caption=caption,
                hashtags=hashtags,
                created_by=created_by,
                changes_summary=changes_summary,
                durations=media.durations,
                check_problems=media.check_problems,
                video_key=media.video_key,
                preview_key=media.preview_key,
                thumbnail_key=media.thumbnail_key,
                size_bytes=media.size_bytes,
                duration_sec=media.duration_sec,
                generation_log_key=media.generation_log_key,
                created_at=now,
                updated_at=now,
            )
        )
        await self._session.flush()

    async def versions(self, reel_id: uuid.UUID) -> list[ReelVersionDto]:
        rows = await self._session.scalars(
            select(ReelVersion)
            .where(ReelVersion.reel_id == reel_id, ReelVersion.deleted_at.is_(None))
            .order_by(ReelVersion.version)
        )
        return [_version(v) for v in rows]

    async def get_version(self, reel_id: uuid.UUID, version: int) -> ReelVersionDto | None:
        row = await self._session.scalar(
            select(ReelVersion).where(
                ReelVersion.reel_id == reel_id,
                ReelVersion.version == version,
                ReelVersion.deleted_at.is_(None),
            )
        )
        return _version(row) if row else None

    async def clear_version_media(self, reel_id: uuid.UUID, version: int) -> None:
        await self._session.execute(
            update(ReelVersion)
            .where(ReelVersion.reel_id == reel_id, ReelVersion.version == version)
            .values(video_key=None, preview_key=None, thumbnail_key=None, updated_at=self._clock.now())
        )

    # feedback
    async def add_feedback(
        self,
        reel_id: uuid.UUID,
        version: int,
        user_id: uuid.UUID | None,
        comment: str,
        source: FeedbackSource = FeedbackSource.DASHBOARD,
    ) -> None:
        now = self._clock.now()
        self._session.add(
            Feedback(
                reel_id=reel_id,
                version=version,
                user_id=user_id,
                source=source,
                comment=comment,
                created_at=now,
                updated_at=now,
            )
        )
        await self._session.flush()

    async def feedback(self, reel_id: uuid.UUID) -> list[FeedbackDto]:
        rows = await self._session.scalars(
            select(Feedback)
            .where(Feedback.reel_id == reel_id, Feedback.deleted_at.is_(None))
            .order_by(Feedback.created_at, Feedback.id)
        )
        return [_feedback(f) for f in rows]

    async def mark_feedback_applied(self, reel_id: uuid.UUID, version: int) -> None:
        await self._session.execute(
            update(Feedback)
            .where(Feedback.reel_id == reel_id, Feedback.applied_in_version.is_(None))
            .values(applied_in_version=version, updated_at=self._clock.now())
        )
