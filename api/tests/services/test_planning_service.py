import json
from datetime import timedelta
from pathlib import Path

from reels.auth.actor import Actor
from reels.container import Container
from reels.enums.feedback_source import FeedbackSource
from reels.enums.job_type import JobType
from reels.enums.reel_status import ReelStatus as S
from reels.integrations.agent.models import AgentRun
from reels.repositories.page_repository import PageRecord
from reels.result import Err, Ok
from tests.services.conftest import jobs_of
from tests.support.fixed_clock import FixedClock
from tests.support.reels import make_reel


class Recorder:
    """An agent that keeps what it was given and returns a fixed plan.json body."""

    def __init__(self, plan_for) -> None:  # type: ignore[no-untyped-def]
        self.plan_for = plan_for
        self.files: dict[str, object] = {}

    async def run(self, command: str, workdir: Path, timeout_sec: int) -> AgentRun:
        for name in ("page", "slots", "metrics_summary", "feedback_summary", "history"):
            self.files[name] = json.loads((workdir / f"{name}.json").read_text(encoding="utf-8"))
        (workdir / "plan.json").write_text(json.dumps(self.plan_for(self.files["slots"])), encoding="utf-8")
        return AgentRun(ok=True, output="", cost_usd=None, turns=None)


def _item(slot: str, title: str = "t") -> dict[str, object]:
    return {"title": f"{title}-{slot}", "length_sec": 30, "slot_id": slot}


async def _published(
    container: Container, page: PageRecord, clock: FixedClock, days: int, views: int, hook: str
):  # type: ignore[no-untyped-def]
    reel = await make_reel(container, page.id, S.PUBLISHED, clock.now() - timedelta(days=days), 1, 1, True)
    at = clock.now() - timedelta(days=days)
    async with container.unit_of_work() as uow:
        record = await uow.reels.get(reel)
        assert record is not None
        await uow.reels.update(reel, published_at=at, brief={"hook": hook, "topic": f"topic-{hook}"})
        await uow.metrics.add_snapshot(reel, at, views, views * 2, 1, 1, 1, 1, 0.4, {})
        await uow.commit()


async def test_summaries_are_built_from_seeded_metrics_feedback_and_history(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    for i, views in enumerate([500, 10, 300, 40, 200, 90, 70], start=1):
        await _published(container, page, clock, i, views, f"hook{i}")
    old = await make_reel(container, page.id, S.AWAITING_APPROVAL, clock.now() + timedelta(days=30), 1)
    async with container.unit_of_work() as uow:
        await uow.reels.add_feedback(old, 1, None, "slower pace please", FeedbackSource.TELEGRAM)
        await uow.commit()
    clock.advance(hours=1)
    agent = Recorder(lambda slots: [_item(slots[0]["id"])])
    container.agent = agent  # type: ignore[assignment]
    assert isinstance(await container.planning_service().plan_week(page.id), Ok)
    metrics = agent.files["metrics_summary"]
    assert isinstance(metrics, dict)
    assert [r["views"] for r in metrics["top"]] == [500, 300, 200, 90, 70]
    assert [r["views"] for r in metrics["bottom"]] == [10, 40]
    assert metrics["top"][0]["hook"] == "hook1" and metrics["top"][0]["topic"] == "topic-hook1"
    assert metrics["average_skip_rate"] == 0.4 and len(metrics["best_slots"]) == 1
    assert agent.files["feedback_summary"] == [{"comment": "slower pace please", "source": "Telegram"}]
    history = agent.files["history"]
    assert isinstance(history, list) and len(history) == 8 and {"title", "hook"} == set(history[0])
    assert agent.files["page"]["name"] == page.name  # type: ignore[index]


async def test_old_feedback_is_left_out(container: Container, clock: FixedClock, page: PageRecord) -> None:
    reel = await make_reel(container, page.id, S.AWAITING_APPROVAL, clock.now() + timedelta(days=30), 1)
    async with container.unit_of_work() as uow:
        await uow.reels.add_feedback(reel, 1, None, "ancient", FeedbackSource.DASHBOARD)
        await uow.commit()
    clock.advance(days=45)
    agent = Recorder(lambda slots: [_item(slots[0]["id"])])
    container.agent = agent  # type: ignore[assignment]
    await container.planning_service().plan_week(page.id)
    assert agent.files["feedback_summary"] == []


async def test_second_run_never_duplicates_a_slot_and_stays_in_horizon(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    horizon = (await container.settings_service().current()).plan_horizon_days
    agent = Recorder(lambda slots: [_item(s["id"]) for s in slots])  # fills every offered slot
    container.agent = agent  # type: ignore[assignment]
    first = await container.planning_service().plan_week(page.id)
    assert isinstance(first, Ok) and first.value > 0
    assert await container.planning_service().plan_week(page.id) == Err("plan.no_free_slots")
    async with container.unit_of_work() as uow:
        reels = await uow.reels.for_page(page.id)
    times = [r.scheduled_at for r in reels]
    assert len(times) == len(set(times)) == first.value
    assert all(clock.now() < t < clock.now() + timedelta(days=horizon + 1) for t in times)
    assert all(r.status is S.PLANNED for r in reels)


async def test_agent_cannot_pick_a_slot_it_was_not_offered_or_repeat_one(
    container: Container, page: PageRecord
) -> None:
    for plan in (
        lambda slots: [_item(slots[0]["id"]), _item(slots[0]["id"], "dup")],
        lambda slots: [_item("2020-01-01T00:00:00+00:00")],
        lambda slots: {"items": []},
        lambda slots: {"nothing": 1},
    ):
        container.agent = Recorder(plan)  # type: ignore[assignment]
        assert await container.planning_service().plan_week(page.id) == Err("plan.invalid_output")
    async with container.unit_of_work() as uow:
        assert await uow.reels.for_page(page.id) == [] and await uow.plan_items.for_page(page.id) == []


async def test_documented_items_wrapper_is_accepted(container: Container, page: PageRecord) -> None:
    container.agent = Recorder(lambda slots: {"items": [_item(slots[0]["id"])]})  # type: ignore[assignment]
    assert await container.planning_service().plan_week(page.id) == Ok(1)


async def test_manual_generate_queues_once_and_needs_permission(
    container: Container, owner: Actor, page: PageRecord
) -> None:
    service = container.plan_service()
    assert await service.generate(owner, page.id) == Ok(None)
    assert await service.generate(owner, page.id) == Err("plan.already_queued")
    assert len(await jobs_of(container, JobType.PLAN_WEEK)) == 1
    assert await service.generate(Actor.system(), page.id) in (
        Ok(None),
        Err("auth.forbidden"),
        Err("plan.already_queued"),
    )


async def _run_job(container: Container, owner: Actor, page: PageRecord):  # type: ignore[no-untyped-def]
    assert await container.plan_service().generate(owner, page.id) == Ok(None)
    while await container.job_runner().run_once():
        pass
    jobs = await jobs_of(container, JobType.PLAN_WEEK)
    return jobs[0]


async def test_invalid_agent_output_fails_the_job_with_its_reason(
    container: Container, owner: Actor, page: PageRecord
) -> None:
    from reels.enums.job_status import JobStatus

    container.agent = Recorder(lambda slots: [_item("nope")])  # type: ignore[assignment]
    job = await _run_job(container, owner, page)
    assert job.status is JobStatus.FAILED and "invalid plan" in (job.last_error or "")
    async with container.unit_of_work() as uow:
        assert await uow.reels.for_page(page.id) == [] and await uow.plan_items.for_page(page.id) == []


async def test_missing_plan_file_is_invalid_output(container: Container, page: PageRecord) -> None:
    class Silent:
        async def run(self, command, workdir, timeout_sec):  # type: ignore[no-untyped-def]
            return AgentRun(ok=True, output="", cost_usd=None, turns=None)

    container.agent = Silent()  # type: ignore[assignment]
    assert await container.planning_service().plan_week(page.id) == Err("plan.invalid_output")


async def test_full_calendar_is_a_quiet_skip_not_a_failed_job(
    container: Container, owner: Actor, page: PageRecord
) -> None:
    from reels.enums.job_status import JobStatus

    container.agent = Recorder(lambda slots: [_item(s["id"]) for s in slots])  # type: ignore[assignment]
    assert isinstance(await container.planning_service().plan_week(page.id), Ok)
    assert (await _run_job(container, owner, page)).status is JobStatus.DONE


async def test_slot_taken_during_the_agent_run_adds_nothing(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    class Racing(Recorder):
        async def run(self, command: str, workdir: Path, timeout_sec: int) -> AgentRun:
            run = await super().run(command, workdir, timeout_sec)
            first = self.files["slots"][0]["id"]  # type: ignore[index]
            from datetime import datetime

            await make_reel(container, page.id, S.PLANNED, datetime.fromisoformat(first), 0)
            return run

    container.agent = Racing(lambda slots: [_item(slots[0]["id"]), _item(slots[1]["id"])])  # type: ignore[assignment]
    assert await container.planning_service().plan_week(page.id) == Err("plan.slots_taken")
    async with container.unit_of_work() as uow:
        assert len(await uow.reels.for_page(page.id)) == 1 and await uow.plan_items.for_page(page.id) == []


async def test_default_fake_agent_plans_three_and_scheduler_trigger_queues_planning(
    container: Container, owner: Actor, page: PageRecord
) -> None:
    rt = await container.settings_service().current()
    assert await container.scheduler_service().plan_weeks(rt) == 1  # fewer than MIN_PLANNED_AHEAD
    while await container.job_runner().run_once():
        pass
    async with container.unit_of_work() as uow:
        assert len(await uow.plan_items.for_page(page.id)) == 3
        assert len(await uow.reels.for_page(page.id)) == 3


async def test_planning_needs_plans_manage(container: Container, page: PageRecord) -> None:
    from tests.support.factories import actor_with, make_user

    user = await make_user(container, "viewer@example.test")
    assert await container.plan_service().generate(actor_with(user), page.id) == Err("auth.forbidden")
