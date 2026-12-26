import uuid
from collections.abc import Collection
from datetime import datetime

from reels.auth.actor import Actor
from reels.clock_protocol import Clock
from reels.constants.audit_actions import AuditAction, AuditEntity
from reels.constants.limits import PAGE_SIZE_MAX
from reels.constants.permissions import Permission
from reels.domain.reel_workflow import ReelState, ReelWorkflow
from reels.dtos.audit import AuditFilter
from reels.dtos.reel import (
    CalendarItemDto,
    MediaUrlsDto,
    ReelCreateDto,
    ReelDetailDto,
    ReelDto,
    ReelFilter,
    ReelListDto,
)
from reels.enums.feedback_source import FeedbackSource
from reels.enums.job_type import JobType
from reels.enums.late_approval_policy import LateApprovalPolicy
from reels.enums.reel_event import ReelEvent
from reels.enums.reel_status import ReelStatus
from reels.integrations.storage.client import StorageClient
from reels.repositories.reel_repository import ReelRecord
from reels.repositories.unit_of_work import UnitOfWork, UnitOfWorkFactory
from reels.result import Err, Ok, Result
from reels.services.audit_entries import audit_entry
from reels.services.job_enqueuer import JobEnqueuer
from reels.services.reel_creation import create_reel
from reels.services.reel_mapping import reel_dto
from reels.services.reel_transitioner import ReelTransitioner, reel_key
from reels.services.settings_service import SettingsService
from reels.services.slot_finder import SlotFinder


class ReelService:
    """What users do to reels (dashboard, Telegram, CLI): create, approve, comment, reschedule, drop, retry,
    regenerate — plus the reads. Every write checks its permission, locks the reel, goes through
    `ReelWorkflow`, and commits its audit row with the change."""

    def __init__(
        self,
        uow_factory: UnitOfWorkFactory,
        clock: Clock,
        settings: SettingsService,
        transitioner: ReelTransitioner,
        enqueuer: JobEnqueuer,
        slots: SlotFinder,
        storage: StorageClient,
        media_url_ttl_sec: int,
    ) -> None:
        self._uow = uow_factory
        self._clock = clock
        self._settings = settings
        self._transitioner = transitioner
        self._enqueuer = enqueuer
        self._slots = slots
        self._storage = storage
        self._media_ttl = media_url_ttl_sec

    # reads
    async def list_reels(self, f: ReelFilter) -> ReelListDto:
        async with self._uow() as uow:
            reels, total = await uow.reels.search(f)
            names = await self._page_names(uow)
        now = self._clock.now()
        return ReelListDto(items=[reel_dto(r, names.get(r.page_id, ""), now) for r in reels], total=total)

    async def get_detail(self, reel_id: uuid.UUID) -> ReelDetailDto | None:
        async with self._uow() as uow:
            reel = await uow.reels.get(reel_id)
            if reel is None:
                return None
            names = await self._page_names(uow)
            timeline = await uow.audit.search(
                AuditFilter(entity_type=AuditEntity.REEL.value, entity_id=reel_id, limit=PAGE_SIZE_MAX)
            )
            return ReelDetailDto(
                reel=reel_dto(reel, names.get(reel.page_id, ""), self._clock.now()),
                brief=reel.brief,
                versions=await uow.reels.versions(reel_id),
                feedback=await uow.reels.feedback(reel_id),
                timeline=list(reversed(timeline)),
            )

    async def open_reels(
        self, actor: Actor, statuses: Collection[ReelStatus], limit: int
    ) -> Result[list[ReelDto]]:
        """Reels still moving through the workflow (for the Telegram /status and /queue lists)."""
        if not actor.can(Permission.REELS_VIEW):
            return Err("auth.forbidden")
        async with self._uow() as uow:
            reels = await uow.reels.with_statuses(statuses, limit)
            names = await self._page_names(uow)
        now = self._clock.now()
        return Ok([reel_dto(r, names.get(r.page_id, ""), now) for r in reels])

    async def calendar(
        self, date_from: datetime, date_to: datetime, page_id: uuid.UUID | None
    ) -> list[CalendarItemDto]:
        async with self._uow() as uow:
            reels, _ = await uow.reels.search(
                ReelFilter(page_id=page_id, date_from=date_from, date_to=date_to, limit=PAGE_SIZE_MAX)
            )
            names = await self._page_names(uow)
        return [
            CalendarItemDto(
                reel_id=r.id,
                page_id=r.page_id,
                page_name=names.get(r.page_id, ""),
                title=r.title,
                status=r.status,
                scheduled_at=r.scheduled_at,
            )
            for r in reels
            if r.status is not ReelStatus.DROPPED
        ]

    async def media_urls(self, reel_id: uuid.UUID, version: int) -> Result[MediaUrlsDto]:
        async with self._uow() as uow:
            if await uow.reels.get(reel_id) is None:
                return Err("reels.not_found")
            found = await uow.reels.get_version(reel_id, version)
        if found is None:
            return Err("reels.version_not_found")

        async def sign(key: str | None) -> str | None:
            return await self._storage.signed_url(key, self._media_ttl) if key else None

        return Ok(
            MediaUrlsDto(
                video_url=await sign(found.video_key),
                preview_url=await sign(found.preview_key),
                thumbnail_url=await sign(found.thumbnail_key),
            )
        )

    @staticmethod
    async def _page_names(uow: UnitOfWork) -> dict[uuid.UUID, str]:
        return {p.id: p.name for p in await uow.pages.all_pages()}

    # writes
    async def create(self, actor: Actor, dto: ReelCreateDto) -> Result[ReelDto]:
        if not actor.can(Permission.PLANS_MANAGE):
            return Err("auth.forbidden")
        now = self._clock.now()
        if dto.scheduled_at is not None and (dto.scheduled_at.tzinfo is None or dto.scheduled_at <= now):
            return Err("reels.invalid_time")
        async with self._uow() as uow:
            page = await uow.pages.get(dto.page_id)
            if page is None or not page.active:
                return Err("pages.not_found")
            when = dto.scheduled_at or await self._slots.next_free(uow, page, now)
            if when is None:
                return Err("reels.no_free_slot")
            if dto.scheduled_at and await self._slots.is_taken(uow, page.id, when):
                return Err("reels.slot_taken")
            brief = {
                "title": dto.title,
                "goal": dto.goal,
                "hook": dto.hook,
                "topic": dto.topic,
                "length_sec": dto.length_sec,
            }
            reel_id = await create_reel(uow, actor, page.id, dto.title, brief, when, None)
            await uow.commit()
            reel = await uow.reels.get(reel_id)
        assert reel is not None
        return Ok(reel_dto(reel, page.name, now))

    async def approve(self, actor: Actor, reel_id: uuid.UUID, version: int) -> Result[ReelDto]:
        if not actor.can(Permission.REELS_APPROVE):
            return Err("auth.forbidden")
        policy = (await self._settings.current()).late_approval_policy
        async with self._uow() as uow:
            reel = await uow.reels.get(reel_id, lock=True)
            if reel is None:
                return Err("reels.not_found")
            if version < reel.current_version:
                return await self._refuse_stale(uow, actor, reel, version)
            result = await self._transitioner.apply(
                uow,
                actor,
                reel,
                [ReelEvent.APPROVE],
                AuditAction.REEL_APPROVED,
                version=version,
                refusal=AuditAction.REEL_REFUSED,
            )
            if isinstance(result, Err):
                return result
            approved = result.value
            now = self._clock.now()
            if approved.scheduled_at <= now:
                moved = await self._late_slot(uow, reel, policy)
                await uow.reels.update(reel_id, scheduled_at=moved, reminder_sent_at=None)
                approved = approved.model_copy(update={"scheduled_at": moved})
            await uow.commit()
            return Ok(await self._dto(uow, approved))

    async def comment(
        self,
        actor: Actor,
        reel_id: uuid.UUID,
        version: int,
        comment: str,
        source: FeedbackSource = FeedbackSource.DASHBOARD,
    ) -> Result[ReelDto]:
        """Changes requested: the comment is stored and the reel is regenerated as a new version."""
        if not actor.can(Permission.REELS_COMMENT):
            return Err("auth.forbidden")
        text = comment.strip()
        if not text:
            return Err("reels.comment.empty")
        async with self._uow() as uow:
            reel = await uow.reels.get(reel_id, lock=True)
            if reel is None:
                return Err("reels.not_found")
            result = await self._transitioner.apply(
                uow,
                actor,
                reel,
                [ReelEvent.REQUEST_CHANGES, ReelEvent.REGENERATE],
                AuditAction.REEL_COMMENTED,
                version=version,
                data={"source": source.value, "length": len(text)},
                refusal=AuditAction.REEL_REFUSED,
            )
            if isinstance(result, Err):
                return result
            await uow.reels.add_feedback(reel_id, version, actor.user_id, text, source)
            await self._enqueue_regenerate(uow, reel_id, reel.current_version)
            await uow.commit()
            return Ok(await self._dto(uow, result.value))

    async def regenerate(self, actor: Actor, reel_id: uuid.UUID, reason: str) -> Result[ReelDto]:
        """Owner override: regenerate without a viewer comment. The reason becomes feedback for the agent."""
        if not actor.can(Permission.REELS_REGENERATE):
            return Err("auth.forbidden")
        text = reason.strip()
        if not text:
            return Err("reels.reason_required")
        async with self._uow() as uow:
            reel = await uow.reels.get(reel_id, lock=True)
            if reel is None:
                return Err("reels.not_found")
            result = await self._transitioner.apply(
                uow, actor, reel, [ReelEvent.REGENERATE], AuditAction.REEL_REGENERATE_REQUESTED, reason=text
            )
            if isinstance(result, Err):
                return result
            await uow.reels.add_feedback(
                reel_id, reel.current_version, actor.user_id, text, FeedbackSource.DASHBOARD
            )
            await self._enqueue_regenerate(uow, reel_id, reel.current_version)
            await uow.commit()
            return Ok(await self._dto(uow, result.value))

    async def reschedule(
        self, actor: Actor, reel_id: uuid.UUID, scheduled_at: datetime | None, next_free_slot: bool
    ) -> Result[ReelDto]:
        if not actor.can(Permission.REELS_RESCHEDULE):
            return Err("auth.forbidden")
        now = self._clock.now()
        if next_free_slot == (scheduled_at is not None):
            return Err("reels.reschedule.choose_one")
        if scheduled_at is not None and (scheduled_at.tzinfo is None or scheduled_at <= now):
            return Err("reels.invalid_time")
        async with self._uow() as uow:
            reel = await uow.reels.get(reel_id, lock=True)
            if reel is None:
                return Err("reels.not_found")
            if not ReelWorkflow.can_reschedule(reel.status):
                return Err("reels.transition.illegal")
            page = await uow.pages.get(reel.page_id)
            assert page is not None
            target = scheduled_at or await self._slots.next_free(uow, page, now, excluding=reel_id)
            if target is None:
                return Err("reels.no_free_slot")
            if scheduled_at and await self._slots.is_taken(uow, page.id, target, excluding=reel_id):
                return Err("reels.slot_taken")
            await uow.reels.update(reel_id, scheduled_at=target, reminder_sent_at=None)
            data = {
                "from": reel.scheduled_at.isoformat(),
                "to": target.isoformat(),
                "next_free_slot": next_free_slot,
            }
            await uow.audit.add(
                audit_entry(actor, AuditAction.REEL_RESCHEDULED, AuditEntity.REEL, reel_id, data)
            )
            await uow.commit()
            return Ok(await self._dto(uow, reel.model_copy(update={"scheduled_at": target})))

    async def drop(self, actor: Actor, reel_id: uuid.UUID, reason: str) -> Result[ReelDto]:
        if not actor.can(Permission.REELS_DROP):
            return Err("auth.forbidden")
        text = reason.strip()
        if not text:
            return Err("reels.reason_required")
        async with self._uow() as uow:
            reel = await uow.reels.get(reel_id, lock=True)
            if reel is None:
                return Err("reels.not_found")
            result = await self._transitioner.apply(
                uow,
                actor,
                reel,
                [ReelEvent.DROP],
                AuditAction.REEL_DROPPED,
                reason=text,
                refusal=AuditAction.REEL_REFUSED,
            )
            if isinstance(result, Err):
                return result
            await uow.commit()
            return Ok(await self._dto(uow, result.value))

    async def retry(self, actor: Actor, reel_id: uuid.UUID) -> Result[ReelDto]:
        """Returns a FAILED reel to the step that failed and queues that step again."""
        async with self._uow() as uow:
            reel = await uow.reels.get(reel_id, lock=True)
            if reel is None:
                return Err("reels.not_found")
            target = ReelWorkflow.retry_target(
                ReelState(reel.status, reel.current_version, reel.approved_version)
            )
            needed = (
                Permission.REELS_PUBLISH_RETRY
                if target is ReelStatus.PUBLISHING
                else Permission.REELS_REGENERATE
            )
            if not actor.can(needed):
                return Err("auth.forbidden")
            result = await self._transitioner.apply(
                uow, actor, reel, [ReelEvent.RETRY], AuditAction.REEL_RETRIED, data={"step": target.value}
            )
            if isinstance(result, Err):
                return result
            await self._enqueue_step(uow, reel_id, target, reel.current_version)
            await uow.commit()
            return Ok(await self._dto(uow, result.value))

    # helpers
    async def _enqueue_step(
        self, uow: UnitOfWork, reel_id: uuid.UUID, step: ReelStatus, version: int
    ) -> None:
        if step is ReelStatus.PUBLISHING:
            await self._enqueuer.enqueue(
                uow, JobType.PUBLISH_REEL, {"reel_id": str(reel_id)}, reel_key("publish", reel_id, version)
            )
        elif step is ReelStatus.REGENERATING:
            await self._enqueue_regenerate(uow, reel_id, version)
        else:
            await self._enqueuer.enqueue(
                uow, JobType.GENERATE_REEL, {"reel_id": str(reel_id)}, reel_key("generate", reel_id)
            )

    async def _enqueue_regenerate(self, uow: UnitOfWork, reel_id: uuid.UUID, version: int) -> None:
        await self._enqueuer.enqueue(
            uow, JobType.REGENERATE_REEL, {"reel_id": str(reel_id)}, reel_key("regenerate", reel_id, version)
        )

    async def _refuse_stale(
        self, uow: UnitOfWork, actor: Actor, reel: ReelRecord, version: int
    ) -> Result[ReelDto]:
        data = {
            "version": version,
            "current_version": reel.current_version,
            "error": "reels.approve.stale_version",
        }
        await uow.audit.add(audit_entry(actor, AuditAction.REEL_REFUSED, AuditEntity.REEL, reel.id, data))
        await uow.commit()
        return Err("reels.approve.stale_version")

    async def _late_slot(self, uow: UnitOfWork, reel: ReelRecord, policy: LateApprovalPolicy) -> datetime:
        now = self._clock.now()
        if policy is LateApprovalPolicy.IMMEDIATELY:
            return now
        page = await uow.pages.get(reel.page_id)
        assert page is not None
        found = await self._slots.next_free(uow, page, now, excluding=reel.id)
        return found or now  # a page without slots publishes right away rather than never

    async def _dto(self, uow: UnitOfWork, reel: ReelRecord) -> ReelDto:
        page = await uow.pages.get(reel.page_id)
        return reel_dto(reel, page.name if page else "", self._clock.now())
