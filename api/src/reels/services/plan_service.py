import uuid
from datetime import datetime

from reels.auth.actor import Actor
from reels.clock_protocol import Clock
from reels.constants.audit_actions import AuditAction, AuditEntity
from reels.constants.permissions import Permission
from reels.dtos.plan import PlanItemDto, PlanItemWriteDto
from reels.enums.job_type import JobType
from reels.enums.plan_item_source import PlanItemSource
from reels.repositories.plan_repository import PlanItemRecord
from reels.repositories.unit_of_work import UnitOfWorkFactory
from reels.result import Err, Ok, Result
from reels.services.audit_entries import audit_entry
from reels.services.job_enqueuer import JobEnqueuer


def plan_item_dto(item: PlanItemRecord) -> PlanItemDto:
    return PlanItemDto.model_validate(item.model_dump())


class PlanService:
    """The owner's plan: items per page, and the request for the planning agent to fill the next weeks."""

    def __init__(self, uow_factory: UnitOfWorkFactory, clock: Clock, enqueuer: JobEnqueuer) -> None:
        self._uow = uow_factory
        self._clock = clock
        self._enqueuer = enqueuer

    async def list_items(self, page_id: uuid.UUID) -> Result[list[PlanItemDto]]:
        async with self._uow() as uow:
            if await uow.pages.get(page_id) is None:
                return Err("pages.not_found")
            return Ok([plan_item_dto(i) for i in await uow.plan_items.for_page(page_id)])

    async def create(self, actor: Actor, page_id: uuid.UUID, dto: PlanItemWriteDto) -> Result[PlanItemDto]:
        if not actor.can(Permission.PLANS_MANAGE):
            return Err("auth.forbidden")
        if not self._valid_time(dto.scheduled_at):
            return Err("reels.invalid_time")
        async with self._uow() as uow:
            if await uow.pages.get(page_id) is None:
                return Err("pages.not_found")
            item_id = await uow.plan_items.add(
                page_id,
                dto.title,
                dto.goal,
                dto.hook,
                dto.length_sec,
                dto.topic,
                dto.scheduled_at,
                PlanItemSource.OWNER,
                False,
            )
            await uow.audit.add(
                audit_entry(
                    actor, AuditAction.PLAN_ITEM_CREATED, AuditEntity.PLAN_ITEM, item_id, {"title": dto.title}
                )
            )
            await uow.commit()
            item = await uow.plan_items.get(item_id)
        assert item is not None
        return Ok(plan_item_dto(item))

    async def update(self, actor: Actor, item_id: uuid.UUID, dto: PlanItemWriteDto) -> Result[PlanItemDto]:
        if not actor.can(Permission.PLANS_MANAGE):
            return Err("auth.forbidden")
        if not self._valid_time(dto.scheduled_at):
            return Err("reels.invalid_time")
        async with self._uow() as uow:
            item = await uow.plan_items.get(item_id)
            if item is None:
                return Err("plan.not_found")
            if item.used:
                return Err("plan.item_in_use")  # a reel already exists; change the reel instead
            await uow.plan_items.update(
                item_id,
                title=dto.title,
                goal=dto.goal,
                hook=dto.hook,
                topic=dto.topic,
                length_sec=dto.length_sec,
                scheduled_at=dto.scheduled_at,
            )
            await uow.audit.add(
                audit_entry(
                    actor, AuditAction.PLAN_ITEM_UPDATED, AuditEntity.PLAN_ITEM, item_id, {"title": dto.title}
                )
            )
            await uow.commit()
            updated = await uow.plan_items.get(item_id)
        assert updated is not None
        return Ok(plan_item_dto(updated))

    async def delete(self, actor: Actor, item_id: uuid.UUID) -> Result[None]:
        if not actor.can(Permission.PLANS_MANAGE):
            return Err("auth.forbidden")
        async with self._uow() as uow:
            item = await uow.plan_items.get(item_id)
            if item is None:
                return Err("plan.not_found")
            if item.used:
                return Err("plan.item_in_use")
            await uow.plan_items.soft_delete(item_id)
            await uow.audit.add(
                audit_entry(actor, AuditAction.PLAN_ITEM_DELETED, AuditEntity.PLAN_ITEM, item_id)
            )
            await uow.commit()
        return Ok(None)

    async def generate(self, actor: Actor, page_id: uuid.UUID) -> Result[None]:
        """Asks the planning agent for the next weeks of reels (a `PlanWeek` job)."""
        if not actor.can(Permission.PLANS_MANAGE):
            return Err("auth.forbidden")
        async with self._uow() as uow:
            page = await uow.pages.get(page_id)
            if page is None:
                return Err("pages.not_found")
            queued = await self._enqueuer.enqueue(
                uow, JobType.PLAN_WEEK, {"page_id": str(page_id)}, f"plan:{page_id}:manual"
            )
            if queued is None:
                return Err("plan.already_queued")
            await uow.audit.add(audit_entry(actor, AuditAction.PLAN_REQUESTED, AuditEntity.PAGE, page_id))
            await uow.commit()
        return Ok(None)

    @staticmethod
    def _valid_time(moment: datetime | None) -> bool:
        return moment is None or moment.tzinfo is not None
