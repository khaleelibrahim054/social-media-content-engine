import uuid
from datetime import time, timedelta

from reels.auth.actor import Actor
from reels.auth.password_hasher import PasswordHasher
from reels.clock_protocol import Clock
from reels.constants import scenarios as qa
from reels.constants.audit_actions import AuditAction, AuditEntity
from reels.dtos.seed import SeedSummaryDto
from reels.enums.plan_item_source import PlanItemSource
from reels.enums.reel_status import ReelStatus
from reels.enums.role_key import RoleKey
from reels.enums.user_status import UserStatus
from reels.repositories.unit_of_work import UnitOfWork, UnitOfWorkFactory
from reels.result import Err, Ok, Result
from reels.services.audit_entries import audit_entry
from reels.services.role_service import RoleService


class ScenarioService:
    """Demo data for local work: one `[Claude QA]` page with slots and plan items, a Reviewer account and a
    reel in every status. It refuses to run on a server. Reels are inserted directly in their status: the one
    place status is not reached through the workflow, because there is nothing to transition from."""

    def __init__(
        self,
        uow_factory: UnitOfWorkFactory,
        clock: Clock,
        hasher: PasswordHasher,
        roles: RoleService,
        is_server: bool,
    ) -> None:
        self._uow = uow_factory
        self._clock = clock
        self._hasher = hasher
        self._roles = roles
        self._is_server = is_server

    async def seed(self) -> Result[SeedSummaryDto]:
        if self._is_server:
            return Err("seed.refused_on_server")
        await self._roles.ensure_system_roles()
        actor = Actor.system()
        async with self._uow() as uow:
            reviewer = await uow.users.get_by_email(qa.QA_REVIEWER_EMAIL)
            if reviewer is None:
                reviewer = await uow.users.add(
                    qa.QA_REVIEWER_EMAIL,
                    qa.QA_REVIEWER_NAME,
                    UserStatus.ACTIVE,
                    await self._hasher.hash(qa.QA_REVIEWER_PASSWORD),
                )
                role = await uow.roles.get_by_system_key(RoleKey.REVIEWER)
                assert role is not None
                await uow.users.set_roles(reviewer.id, [role.id])
            existing = await uow.pages.get_by_slug(qa.QA_PAGE_SLUG)
            if existing:
                await uow.commit()
                return Ok(await self._summary(uow, existing.id, created=False))
            page_id = await uow.pages.add(
                qa.QA_PAGE_NAME, qa.QA_PAGE_SLUG, "Asia/Kolkata", qa.QA_PAGE_PROFILE
            )
            for weekday, hour, minute in qa.QA_SLOTS:
                await uow.pages.add_slot(page_id, weekday, time(hour, minute))
            now = self._clock.now()
            item_ids = []
            for i, (title, goal, hook, length, topic) in enumerate(qa.QA_PLAN_ITEMS):
                item_ids.append(
                    await uow.plan_items.add(
                        page_id,
                        f"{qa.QA_PREFIX} {title}",
                        goal,
                        hook,
                        length,
                        topic,
                        now + timedelta(days=qa.QA_PLAN_ITEM_FIRST_DAY_OFFSET + i),
                        PlanItemSource.OWNER,
                        used=False,
                    )
                )
            for i, title in enumerate(qa.QA_AGENT_PLAN_ITEMS):
                await uow.plan_items.add(
                    page_id,
                    f"{qa.QA_PREFIX} {title}",
                    "",
                    "",
                    qa.QA_AGENT_PLAN_ITEM_LENGTH_SEC,
                    "offers",
                    None,
                    PlanItemSource.AGENT,
                    used=i == 0,
                )
            await self._reels_in_every_status(uow, page_id, reviewer.id)
            await uow.audit.add(
                audit_entry(
                    actor, AuditAction.SYSTEM_SEEDED, AuditEntity.PAGE, page_id, {"slug": qa.QA_PAGE_SLUG}
                )
            )
            await uow.commit()
            return Ok(await self._summary(uow, page_id, created=True))

    async def _reels_in_every_status(
        self, uow: UnitOfWork, page_id: uuid.UUID, reviewer_id: uuid.UUID
    ) -> None:
        now = self._clock.now()
        for i, status in enumerate(ReelStatus):
            has_version = status is not ReelStatus.PLANNED
            approved = status in {ReelStatus.APPROVED, ReelStatus.PUBLISHING, ReelStatus.PUBLISHED}
            reel_id = await uow.reels.add(
                page_id=page_id,
                plan_item_id=None,
                title=f"{qa.QA_PREFIX} {status.value.replace('_', ' ').title()} reel",
                brief={"topic": "demo", "scenario": status.value},
                status=status,
                scheduled_at=now + timedelta(days=i - qa.QA_REEL_DAY_OFFSET, hours=1),
                current_version=1 if has_version else 0,
                approved_version=1 if approved else None,
                approved_by=reviewer_id if approved else None,
                last_error="Demo failure: the renderer timed out" if status is ReelStatus.FAILED else None,
            )
            if has_version:
                await uow.reels.add_version(reel_id, 1, {"scenes": []}, "demo caption", ["#qa"])
            if status is ReelStatus.CHANGES_REQUESTED:
                await uow.reels.add_feedback(reel_id, 1, reviewer_id, "Make the hook shorter")

    async def _summary(self, uow: UnitOfWork, page_id: uuid.UUID, created: bool) -> SeedSummaryDto:
        return SeedSummaryDto(
            page_id=page_id,
            slots=await uow.pages.count_slots(page_id),
            plan_items=len(await uow.plan_items.for_page(page_id)),
            reels=len(await uow.reels.for_page(page_id)),
            reviewer_email=qa.QA_REVIEWER_EMAIL,
            created=created,
        )
