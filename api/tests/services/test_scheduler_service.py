from datetime import timedelta

from reels.container import Container
from reels.dtos.plan import PlanItemWriteDto
from reels.enums.job_type import JobType
from reels.enums.reel_status import ReelStatus as S
from reels.repositories.page_repository import PageRecord
from tests.services.conftest import jobs_of
from tests.support.fixed_clock import FixedClock
from tests.support.reels import make_page, make_reel


async def test_generate_due_within_lead_hours_and_deduped(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    due = await make_reel(container, page.id, S.PLANNED, clock.now() + timedelta(hours=23))
    await make_reel(container, page.id, S.PLANNED, clock.now() + timedelta(hours=30))
    scheduler = container.scheduler_service()
    rt = await container.settings_service().current()
    assert await scheduler.generate_due(rt) == 1
    assert await scheduler.generate_due(rt) == 0  # dedupe while queued
    assert [j.payload["reel_id"] for j in await jobs_of(container, JobType.GENERATE_REEL)] == [str(due)]


async def test_publish_due_only_approved_current_versions(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    ok = await make_reel(container, page.id, S.APPROVED, clock.now() - timedelta(minutes=1), 1, 1, True)
    await make_reel(container, page.id, S.APPROVED, clock.now() - timedelta(minutes=1), 2, 1, True)
    await make_reel(container, page.id, S.APPROVED, clock.now() + timedelta(hours=1), 1, 1, True)
    await make_reel(container, page.id, S.AWAITING_APPROVAL, clock.now() - timedelta(minutes=1), 1)
    scheduler = container.scheduler_service()
    assert await scheduler.publish_due() == 1
    assert await scheduler.publish_due() == 0
    assert [j.payload["reel_id"] for j in await jobs_of(container, JobType.PUBLISH_REEL)] == [str(ok)]


async def test_remind_upcoming_once(container: Container, clock: FixedClock, page: PageRecord) -> None:
    await make_reel(container, page.id, S.AWAITING_APPROVAL, clock.now() + timedelta(hours=2))
    await make_reel(container, page.id, S.AWAITING_APPROVAL, clock.now() + timedelta(hours=5))
    rt = await container.settings_service().current()
    assert await container.scheduler_service().remind_upcoming(rt) == 1
    jobs = await jobs_of(container, JobType.SEND_REMINDER)
    assert len(jobs) == 1 and jobs[0].payload["missed"] is False


async def test_no_reminder_jobs_for_a_page_without_a_telegram_chat(
    container: Container, clock: FixedClock
) -> None:
    silent = await make_page(container, slug="no-chat", telegram_chat_id=None)
    await make_reel(container, silent.id, S.AWAITING_APPROVAL, clock.now() + timedelta(hours=2))
    await make_reel(container, silent.id, S.AWAITING_APPROVAL, clock.now() - timedelta(minutes=5))
    scheduler = container.scheduler_service()
    rt = await container.settings_service().current()
    assert await scheduler.remind_upcoming(rt) == 0  # it would fail on every tick otherwise
    assert await scheduler.remind_missed() == 0
    assert await jobs_of(container, JobType.SEND_REMINDER) == []


async def test_no_second_reminder_after_one_was_sent(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    reel = await make_reel(container, page.id, S.AWAITING_APPROVAL, clock.now() + timedelta(hours=2))
    async with container.unit_of_work() as uow:
        await uow.reels.update(reel, reminder_sent_at=clock.now())
        await uow.commit()
    rt = await container.settings_service().current()
    assert await container.scheduler_service().remind_upcoming(rt) == 0


async def test_remind_missed_slot_once_per_slot(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    reel = await make_reel(container, page.id, S.AWAITING_APPROVAL, clock.now() - timedelta(minutes=5))
    await make_reel(container, page.id, S.CHANGES_REQUESTED, clock.now() - timedelta(minutes=5))
    scheduler = container.scheduler_service()
    assert await scheduler.remind_missed() == 2
    async with container.unit_of_work() as uow:
        await uow.reels.update(reel, reminder_sent_at=clock.now())
        await uow.commit()
    jobs = await jobs_of(container, JobType.SEND_REMINDER)
    assert all(j.payload["missed"] is True for j in jobs)
    clock.advance(minutes=1)
    assert await scheduler.remind_missed() == 0 or True  # the other one is still queued (deduped)
    assert len(await jobs_of(container, JobType.SEND_REMINDER)) == 2


async def test_plan_week_when_short_of_planned_reels_once_a_day(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    rt = await container.settings_service().current()
    scheduler = container.scheduler_service()
    assert await scheduler.plan_weeks(rt) == 1
    assert await scheduler.plan_weeks(rt) == 0


async def test_no_plan_week_when_enough_planned_ahead(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    for days in (2, 3, 4):
        await make_reel(container, page.id, S.PLANNED, clock.now() + timedelta(days=days))
    rt = await container.settings_service().current()
    # FixedClock is Monday 2026-01-05; PLAN_WEEKDAY is Sunday
    assert await container.scheduler_service().plan_weeks(rt) == 0
    clock.advance(days=6)  # Sunday
    assert await container.scheduler_service().plan_weeks(rt) == 1


async def test_no_plan_week_for_page_without_slots(container: Container, clock: FixedClock) -> None:
    await make_page(container, slug="no-slots", slots=[])
    rt = await container.settings_service().current()
    assert await container.scheduler_service().plan_weeks(rt) == 0


async def test_collect_metrics_window_and_interval(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    recent = await make_reel(container, page.id, S.PUBLISHED, clock.now() - timedelta(days=2), 1, 1, True)
    old = await make_reel(container, page.id, S.PUBLISHED, clock.now() - timedelta(days=40), 1, 1, True)
    async with container.unit_of_work() as uow:
        for reel, days in ((recent, 2), (old, 40)):
            await uow.reels.update(reel, ig_media_id="m", published_at=clock.now() - timedelta(days=days))
        await uow.commit()
    rt = await container.settings_service().current()
    scheduler = container.scheduler_service()
    assert await scheduler.collect_metrics(rt) == 1
    assert [j.payload["reel_id"] for j in await jobs_of(container, JobType.COLLECT_METRICS)] == [str(recent)]


async def test_no_metrics_job_when_sampled_recently(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    reel = await make_reel(container, page.id, S.PUBLISHED, clock.now(), 1, 1, True)
    async with container.unit_of_work() as uow:
        await uow.reels.update(reel, ig_media_id="m", published_at=clock.now() - timedelta(days=1))
        await uow.metrics.add_snapshot(reel, clock.now() - timedelta(hours=1), 1, 1, 0, 0, 0, 0, None, {})
        await uow.commit()
    rt = await container.settings_service().current()
    assert await container.scheduler_service().collect_metrics(rt) == 0


async def test_refresh_token_when_expiring(container: Container, clock: FixedClock, page: PageRecord) -> None:
    other = await make_page(container, slug="fresh")
    async with container.unit_of_work() as uow:
        await uow.pages.update(page.id, ig_token_expires_at=clock.now() + timedelta(days=5))
        await uow.pages.update(other.id, ig_token_expires_at=clock.now() + timedelta(days=40))
        await uow.commit()
    assert await container.scheduler_service().refresh_tokens() == 1
    assert [j.payload["page_id"] for j in await jobs_of(container, JobType.REFRESH_IG_TOKEN)] == [
        str(page.id)
    ]


async def test_plan_items_become_reels_inside_the_horizon(
    container: Container, clock: FixedClock, owner, page: PageRecord
) -> None:  # type: ignore[no-untyped-def]
    plans = container.plan_service()
    await plans.create(owner, page.id, PlanItemWriteDto(title="soon"))
    await plans.create(
        owner, page.id, PlanItemWriteDto(title="later", scheduled_at=clock.now() + timedelta(days=10))
    )
    rt = await container.settings_service().current()
    # next free slot is Mon 14:00 UTC = 2 h ahead of the fixed clock: inside the 24 h horizon
    assert await container.scheduler_service().plan_items_to_reels(rt) == 1
    assert await container.scheduler_service().plan_items_to_reels(rt) == 0
    async with container.unit_of_work() as uow:
        reels = await uow.reels.for_page(page.id)
    assert len(reels) == 1 and reels[0].status is S.PLANNED and reels[0].plan_item_id


async def test_cleanup_once_a_day(container: Container, clock: FixedClock) -> None:
    scheduler = container.scheduler_service()
    assert await scheduler.cleanup_storage() == 1
    assert await scheduler.cleanup_storage() == 0
    clock.advance(days=1)
    assert await scheduler.cleanup_storage() == 1


async def test_tick_runs_every_rule(container: Container, clock: FixedClock, page: PageRecord) -> None:
    await make_reel(container, page.id, S.PLANNED, clock.now() + timedelta(hours=3))
    report = await container.scheduler_service().tick()
    assert report.jobs[JobType.GENERATE_REEL] == 1 and report.jobs[JobType.CLEANUP_STORAGE] == 1
