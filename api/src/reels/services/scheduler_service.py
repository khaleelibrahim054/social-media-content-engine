import uuid
from collections import Counter
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any
from zoneinfo import ZoneInfo

from reels.auth.actor import Actor
from reels.clock_protocol import Clock
from reels.domain.reel_workflow import ACTIVE_STATUSES
from reels.domain.runtime_settings import RuntimeSettings
from reels.enums.job_type import JobType
from reels.enums.reel_status import ReelStatus
from reels.repositories.unit_of_work import UnitOfWork, UnitOfWorkFactory
from reels.services.job_enqueuer import JobEnqueuer
from reels.services.reel_creation import create_reel
from reels.services.reel_transitioner import reel_key
from reels.services.settings_service import SettingsService
from reels.services.slot_finder import SlotFinder

WAITING = (ReelStatus.AWAITING_APPROVAL, ReelStatus.CHANGES_REQUESTED)
PLANNED_AHEAD_STATUSES = ACTIVE_STATUSES - {ReelStatus.FAILED}


@dataclass
class TickReport:
    """What one scheduler tick did: jobs newly enqueued per type, and reels created from plan items."""

    jobs: Counter[JobType] = field(default_factory=Counter)
    reels_created: int = 0


class SchedulerService:
    """One tick of the scheduler (spec §6). Each rule is its own method and its own transaction; jobs are
    enqueued with dedupe keys, so ticking again never duplicates work."""

    def __init__(
        self,
        uow_factory: UnitOfWorkFactory,
        clock: Clock,
        settings: SettingsService,
        enqueuer: JobEnqueuer,
        slots: SlotFinder,
        ig_token_refresh_days: int,
    ) -> None:
        self._uow = uow_factory
        self._clock = clock
        self._settings = settings
        self._enqueuer = enqueuer
        self._slots = slots
        self._refresh_days = ig_token_refresh_days
        self._system = Actor.system()

    async def tick(self) -> TickReport:
        rt = await self._settings.current()
        report = TickReport()
        report.reels_created = await self.plan_items_to_reels(rt)
        report.jobs[JobType.GENERATE_REEL] += await self.generate_due(rt)
        report.jobs[JobType.PUBLISH_REEL] += await self.publish_due()
        report.jobs[JobType.SEND_REMINDER] += await self.remind_upcoming(rt) + await self.remind_missed()
        report.jobs[JobType.PLAN_WEEK] += await self.plan_weeks(rt)
        report.jobs[JobType.COLLECT_METRICS] += await self.collect_metrics(rt)
        report.jobs[JobType.REFRESH_IG_TOKEN] += await self.refresh_tokens()
        report.jobs[JobType.CLEANUP_STORAGE] += await self.cleanup_storage()
        return report

    async def _enqueue(
        self, uow: UnitOfWork, job_type: JobType, payload: dict[str, Any], key: str, once_ever: bool = False
    ) -> int:
        return int(await self._enqueuer.enqueue(uow, job_type, payload, key, once_ever=once_ever) is not None)

    async def generate_due(self, rt: RuntimeSettings) -> int:
        """PLANNED reels whose slot is within GENERATE_LEAD_HOURS → GenerateReel."""
        cutoff = self._clock.now() + timedelta(hours=rt.generate_lead_hours)
        async with self._uow() as uow:
            reels = await uow.reels.in_status_scheduled_before([ReelStatus.PLANNED], cutoff)
            count = 0
            for reel in reels:
                count += await self._enqueue(
                    uow, JobType.GENERATE_REEL, {"reel_id": str(reel.id)}, reel_key("generate", reel.id)
                )
            await uow.commit()
        return count

    async def publish_due(self) -> int:
        """APPROVED reels whose slot has come → PublishReel (the job re-checks the approval gate)."""
        async with self._uow() as uow:
            reels = await uow.reels.in_status_scheduled_before([ReelStatus.APPROVED], self._clock.now())
            count = 0
            for reel in reels:
                if reel.approved_version != reel.current_version:
                    continue
                key = reel_key("publish", reel.id, reel.current_version)
                count += await self._enqueue(uow, JobType.PUBLISH_REEL, {"reel_id": str(reel.id)}, key)
            await uow.commit()
        return count

    @staticmethod
    async def _pages_with_chat(uow: UnitOfWork) -> set[uuid.UUID]:
        """Pages a reminder can be delivered to; for the others a reminder job would fail on every tick."""
        return {p.id for p in await uow.pages.all_pages(active_only=False) if p.telegram_chat_id is not None}

    async def remind_upcoming(self, rt: RuntimeSettings) -> int:
        """AWAITING_APPROVAL reels within REMIND_BEFORE_HOURS of their slot, not yet reminded."""
        now = self._clock.now()
        async with self._uow() as uow:
            reels = await uow.reels.in_status_scheduled_before(
                [ReelStatus.AWAITING_APPROVAL], now + timedelta(hours=rt.remind_before_hours)
            )
            count = 0
            chats = await self._pages_with_chat(uow)
            for reel in reels:
                if reel.scheduled_at <= now or reel.reminder_sent_at is not None or reel.page_id not in chats:
                    continue
                payload = {"reel_id": str(reel.id), "missed": False}
                key = reel_key("remind", reel.id, reel.current_version)
                count += await self._enqueue(uow, JobType.SEND_REMINDER, payload, key)
            await uow.commit()
        return count

    async def remind_missed(self) -> int:
        """Reels still waiting for approval after their slot → one "slot missed" reminder per slot time."""
        now = self._clock.now()
        async with self._uow() as uow:
            reels = await uow.reels.in_status_scheduled_before(WAITING, now)
            count = 0
            chats = await self._pages_with_chat(uow)
            for reel in reels:
                if reel.page_id not in chats:
                    continue
                if reel.reminder_sent_at is not None and reel.reminder_sent_at >= reel.scheduled_at:
                    continue
                payload = {"reel_id": str(reel.id), "missed": True}
                key = reel_key("missed", reel.id, reel.scheduled_at.isoformat())
                count += await self._enqueue(uow, JobType.SEND_REMINDER, payload, key)
            await uow.commit()
        return count

    async def plan_weeks(self, rt: RuntimeSettings) -> int:
        """Pages short of planned reels, or on their PLAN_WEEKDAY → PlanWeek (once a day)."""
        now = self._clock.now()
        async with self._uow() as uow:
            count = 0
            for page in await uow.pages.all_pages(active_only=True):
                if not await uow.pages.slots(page.id, active_only=True):
                    continue  # nowhere to put a reel
                local = now.astimezone(ZoneInfo(page.timezone))
                ahead = await uow.reels.count_ahead(page.id, PLANNED_AHEAD_STATUSES, now)
                unused = [
                    i
                    for i in await uow.plan_items.unused_for_page(page.id)
                    if i.scheduled_at is None or i.scheduled_at > now
                ]
                short = ahead + len(unused) < rt.min_planned_ahead
                if not (short or local.weekday() == rt.plan_weekday):
                    continue
                key = f"plan:{page.id}:{local.date().isoformat()}"
                count += await self._enqueue(
                    uow, JobType.PLAN_WEEK, {"page_id": str(page.id)}, key, once_ever=True
                )
            await uow.commit()
        return count

    async def collect_metrics(self, rt: RuntimeSettings) -> int:
        """PUBLISHED reels inside METRICS_WINDOW_DAYS, not sampled for METRICS_INTERVAL_HOURS."""
        now = self._clock.now()
        async with self._uow() as uow:
            count = 0
            for reel in await uow.reels.published_since(now - timedelta(days=rt.metrics_window_days)):
                last = await uow.metrics.last_taken_at(reel.id)
                if reel.ig_media_id is None or (
                    last and last > now - timedelta(hours=rt.metrics_interval_hours)
                ):
                    continue
                count += await self._enqueue(
                    uow, JobType.COLLECT_METRICS, {"reel_id": str(reel.id)}, reel_key("metrics", reel.id)
                )
            await uow.commit()
        return count

    async def refresh_tokens(self) -> int:
        """Instagram tokens expiring within IG_TOKEN_REFRESH_DAYS → RefreshIgToken."""
        cutoff = self._clock.now() + timedelta(days=self._refresh_days)
        async with self._uow() as uow:
            count = 0
            for page in await uow.pages.with_token_expiring_before(cutoff):
                count += await self._enqueue(
                    uow, JobType.REFRESH_IG_TOKEN, {"page_id": str(page.id)}, f"igtoken:{page.id}"
                )
            await uow.commit()
        return count

    async def cleanup_storage(self) -> int:
        """Once a (UTC) day → CleanupStorage."""
        key = f"cleanup:{self._clock.now().date().isoformat()}"
        async with self._uow() as uow:
            count = await self._enqueue(uow, JobType.CLEANUP_STORAGE, {}, key, once_ever=True)
            await uow.commit()
        return count

    async def plan_items_to_reels(self, rt: RuntimeSettings) -> int:
        """Unused plan items whose slot (their own time, or the page's next free slot) is within the generate
        horizon become PLANNED reels with that slot."""
        now = self._clock.now()
        horizon = now + timedelta(hours=rt.generate_lead_hours)
        created = 0
        async with self._uow() as uow:
            for page in await uow.pages.all_pages(active_only=True):
                assigned: list[Any] = []
                for item in await uow.plan_items.unused_for_page(page.id):
                    when = item.scheduled_at if item.scheduled_at and item.scheduled_at > now else None
                    if when is None:
                        when = await self._slots.next_free(uow, page, now, also_taken=assigned)
                    if when is None or when > horizon:
                        continue
                    brief = {
                        "title": item.title,
                        "goal": item.goal,
                        "hook": item.hook,
                        "topic": item.topic,
                        "length_sec": item.length_sec,
                    }
                    await create_reel(uow, self._system, page.id, item.title, brief, when, item.id)
                    await uow.plan_items.update(item.id, used=True)
                    assigned.append(when)
                    created += 1
            await uow.commit()
        return created
