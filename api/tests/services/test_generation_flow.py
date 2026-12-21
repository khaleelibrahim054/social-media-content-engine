"""Plan items → reels → generation → approval request, all with Fakes, driven through the runner."""

from datetime import timedelta

from reels.auth.actor import Actor
from reels.container import Container
from reels.enums.job_type import JobType
from reels.enums.reel_status import ReelStatus as S
from reels.integrations.telegram.fake import FakeTelegram
from reels.repositories.page_repository import PageRecord
from reels.result import Err, Ok
from tests.services.conftest import jobs_of
from tests.support.fixed_clock import FixedClock
from tests.support.reels import make_reel


async def _drain(container: Container) -> int:
    runner = container.job_runner()
    n = 0
    while await runner.run_once():
        n += 1
    return n


async def _reel(container: Container, reel_id):  # type: ignore[no-untyped-def]
    async with container.unit_of_work() as uow:
        reel = await uow.reels.get(reel_id)
    assert reel is not None
    return reel


async def test_planned_reel_is_generated_and_sent_for_approval(
    container: Container, clock: FixedClock, page: PageRecord, telegram: FakeTelegram
) -> None:
    reel_id = await make_reel(container, page.id, S.PLANNED, clock.now() + timedelta(hours=10), 0)
    await container.scheduler_service().tick()
    await _drain(container)
    reel = await _reel(container, reel_id)
    assert reel.status is S.AWAITING_APPROVAL and reel.current_version == 1 and reel.approved_version is None
    assert len(telegram.calls) == 1 and telegram.calls[0].chat_id == page.telegram_chat_id
    assert all(
        b.data and b.data.startswith("a:") and len(b.data) == 18
        for row in telegram.calls[0].buttons or []
        for b in row
    )


async def test_comment_regenerates_as_version_two_with_feedback(
    container: Container, clock: FixedClock, page: PageRecord, owner: Actor
) -> None:
    reel_id = await make_reel(container, page.id, S.PLANNED, clock.now() + timedelta(hours=10), 0)
    await container.scheduler_service().tick()
    await _drain(container)
    assert isinstance(await container.reel_service().comment(owner, reel_id, 1, "make the hook shorter"), Ok)
    await _drain(container)
    reel = await _reel(container, reel_id)
    assert reel.status is S.AWAITING_APPROVAL and reel.current_version == 2
    detail = await container.reel_service().get_detail(reel_id)
    assert detail is not None
    assert [v.version for v in detail.versions] == [1, 2]
    assert detail.feedback[0].applied_in_version == 2 and detail.versions[1].changes_summary
    # the stale v1 approval is refused, v2 is accepted
    assert await container.reel_service().approve(owner, reel_id, 1) == Err("reels.approve.stale_version")
    assert isinstance(await container.reel_service().approve(owner, reel_id, 2), Ok)


async def test_full_path_to_published(
    container: Container,
    clock: FixedClock,
    page: PageRecord,
    owner: Actor,
    storage,
    instagram,  # type: ignore[no-untyped-def]
) -> None:
    reel_id = await make_reel(container, page.id, S.PLANNED, clock.now() + timedelta(hours=1), 0)
    await container.scheduler_service().tick()
    await _drain(container)
    assert isinstance(await container.reel_service().approve(owner, reel_id, 1), Ok)
    clock.advance(hours=2)
    await container.scheduler_service().tick()
    await _drain(container)
    reel = await _reel(container, reel_id)
    # no video_key on the skeleton version → publishing fails cleanly instead of posting
    assert reel.status is S.FAILED and instagram.published == []


async def test_invalid_agent_output_fails_the_reel(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    reel_id = await make_reel(container, page.id, S.PLANNED, clock.now() + timedelta(hours=1), 0)

    class Garbage:
        calls: list[object] = []

        async def run(self, command, workdir, timeout_sec):  # type: ignore[no-untyped-def]
            from reels.integrations.agent.models import AgentRun

            (workdir / "script.json").write_text("not json")
            return AgentRun(ok=True, output="{}", cost_usd=None, turns=None)

    container.agent = Garbage()  # type: ignore[assignment]
    await container.scheduler_service().tick()
    await _drain(container)
    reel = await _reel(container, reel_id)
    assert reel.status is S.FAILED and "invalid script" in (reel.last_error or "")


async def test_plan_week_fills_free_slots_only(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    runtime_days = (await container.settings_service().current()).plan_horizon_days
    assert runtime_days == 14
    taken = await make_reel(container, page.id, S.PLANNED, clock.now().replace(hour=14), 0)  # Monday slot
    result = await container.planning_service().plan_week(page.id)
    assert isinstance(result, Ok) and result.value == 3
    async with container.unit_of_work() as uow:
        reels = await uow.reels.for_page(page.id)
        items = await uow.plan_items.for_page(page.id)
    times = [r.scheduled_at for r in reels]
    assert len(times) == len(set(times)) == 4 and taken in [r.id for r in reels]
    assert all(i.used for i in items) and len(items) == 3
    assert (await jobs_of(container, JobType.PLAN_WEEK)) == []


async def test_plan_week_rejects_invalid_output_without_partial_inserts(
    container: Container, page: PageRecord
) -> None:
    from reels.integrations.agent.models import AgentRun

    class Bad:
        async def run(self, command, workdir, timeout_sec):  # type: ignore[no-untyped-def]
            (workdir / "plan.json").write_text(
                '[{"title":"a","length_sec":30,"slot_id":"2026-01-05T14:00:00+00:00"},'
                '{"title":"b","length_sec":30,"slot_id":"not-a-slot"}]'
            )
            return AgentRun(ok=True, output="", cost_usd=None, turns=None)

    container.agent = Bad()  # type: ignore[assignment]
    assert await container.planning_service().plan_week(page.id) == Err("plan.invalid_output")
    async with container.unit_of_work() as uow:
        assert await uow.reels.for_page(page.id) == [] and await uow.plan_items.for_page(page.id) == []
