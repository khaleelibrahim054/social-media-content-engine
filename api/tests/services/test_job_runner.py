import asyncio
from datetime import timedelta

from reels.container import Container
from reels.domain.job_policy import JobPolicies
from reels.dtos.job import JobDto
from reels.enums.job_status import JobStatus
from reels.enums.job_type import JobType
from reels.enums.reel_status import ReelStatus as S
from reels.integrations.telegram.fake import FakeTelegram
from reels.jobs.errors import JobPermanentError
from reels.jobs.runner import JobRunner
from reels.repositories.page_repository import PageRecord
from reels.result import Err, Ok
from tests.services.conftest import jobs_of
from tests.support.fixed_clock import FixedClock
from tests.support.reels import make_reel


class Failing:
    def __init__(self, error: Exception) -> None:
        self.error = error
        self.calls = 0

    async def handle(self, job: JobDto) -> None:
        self.calls += 1
        raise self.error


class Slow:
    async def handle(self, job: JobDto) -> None:
        await asyncio.sleep(5)


async def enqueue(
    container: Container,
    job_type: JobType = JobType.PLAN_WEEK,
    payload: dict | None = None,
    key: str | None = None,
) -> None:  # type: ignore[type-arg]
    async with container.unit_of_work() as uow:
        await uow.jobs.enqueue(job_type, payload or {}, container.clock.now(), 3, key)
        await uow.commit()


def runner(container: Container, handlers: dict, policies: JobPolicies | None = None) -> JobRunner:  # type: ignore[type-arg]
    return JobRunner(
        container.job_service(), handlers, container.job_failure_service(), policies or container._policies, 0
    )


async def test_every_job_type_has_a_handler(container: Container) -> None:
    assert set(container.job_runner()._handlers) == set(JobType)


async def test_dedupe_key_blocks_a_second_active_job(container: Container) -> None:
    await enqueue(container, key="k")
    await enqueue(container, key="k")
    assert len(await jobs_of(container)) == 1


async def test_two_concurrent_runners_never_take_the_same_job(container: Container) -> None:
    for i in range(6):
        await enqueue(container, key=f"k{i}")
    claimed = await asyncio.gather(*(container.job_service().claim_next(f"w{i}") for i in range(6)))
    ids = [j.id for j in claimed if j]
    assert len(ids) == 6 and len(set(ids)) == 6
    assert await container.job_service().claim_next("w9") is None


async def test_generation_concurrency_limit(container: Container) -> None:
    await enqueue(container, JobType.GENERATE_REEL, key="a")
    await enqueue(container, JobType.GENERATE_REEL, key="b")
    service = container.job_service()
    assert await service.claim_next("w1") is not None
    assert await service.claim_next("w2") is None  # GENERATE_CONCURRENCY = 1


async def test_failure_retries_with_exponential_backoff_then_dead(
    container: Container, clock: FixedClock
) -> None:
    handler = Failing(RuntimeError("boom"))
    run = runner(container, {JobType.PLAN_WEEK: handler})
    await enqueue(container)
    delays = []
    for attempt in (1, 2):
        assert await run.run_once()
        (job,) = await jobs_of(container)
        assert job.status is JobStatus.QUEUED and job.attempts == attempt and "boom" in (job.last_error or "")
        delays.append((job.run_after - clock.now()).total_seconds())
        assert not await run.run_once()  # not due yet
        clock.advance(seconds=delays[-1])
    assert delays == [30, 60]
    assert await run.run_once()
    (job,) = await jobs_of(container)
    assert job.status is JobStatus.DEAD and job.attempts == 3 and handler.calls == 3


async def test_permanent_error_is_failed_without_retry(container: Container) -> None:
    handler = Failing(JobPermanentError("nope"))
    run = runner(container, {JobType.PLAN_WEEK: handler})
    await enqueue(container)
    await run.run_once()
    (job,) = await jobs_of(container)
    assert job.status is JobStatus.FAILED and job.last_error == "nope" and handler.calls == 1


async def test_timeout_counts_as_a_failure(container: Container) -> None:
    policies = JobPolicies(0, 0, 0, 3, 30, 1)  # timeouts of 0 s
    policies = JobPolicies(
        job_timeout_sec=0,
        generate_timeout_sec=0,
        publish_timeout_sec=0,
        max_attempts=3,
        backoff_base_sec=30,
        generate_concurrency=1,
    )
    run = runner(container, {JobType.PLAN_WEEK: Slow()}, policies)
    await enqueue(container)
    await run.run_once()
    (job,) = await jobs_of(container)
    assert job.status is JobStatus.QUEUED and "timed out" in (job.last_error or "")


async def test_dead_generation_job_fails_the_reel_and_alerts(
    container: Container, clock: FixedClock, page: PageRecord, telegram: FakeTelegram
) -> None:
    reel = await make_reel(container, page.id, S.GENERATING, clock.now(), 0)
    await enqueue(container, JobType.GENERATE_REEL, {"reel_id": str(reel)})
    run = runner(container, {JobType.GENERATE_REEL: Failing(RuntimeError("agent died"))})
    for _ in range(3):
        await run.run_once()
        clock.advance(hours=1)
    async with container.unit_of_work() as uow:
        stored = await uow.reels.get(reel)
    assert stored is not None and stored.status is S.FAILED and "agent died" in (stored.last_error or "")
    assert any(c.method == "send_message" and "agent died" in (c.text or "") for c in telegram.calls)


async def test_stale_running_job_is_recovered(container: Container, clock: FixedClock) -> None:
    await enqueue(container)
    assert await container.job_service().claim_next("crashed") is not None
    assert await container.job_service().recover_stale() == 0
    clock.advance(hours=2)
    assert await container.job_service().recover_stale() == 1
    (job,) = await jobs_of(container)
    assert job.status is JobStatus.QUEUED


async def test_retry_job_needs_failed_status(container: Container, clock: FixedClock, owner) -> None:  # type: ignore[no-untyped-def]
    handler = Failing(JobPermanentError("nope"))
    await enqueue(container)
    await runner(container, {JobType.PLAN_WEEK: handler}).run_once()
    (job,) = await jobs_of(container)
    retried = await container.job_service().retry(owner, job.id)
    assert (
        isinstance(retried, Ok) and retried.value.status is JobStatus.QUEUED and retried.value.attempts == 0
    )
    assert await container.job_service().retry(owner, job.id) == Err("jobs.not_retryable")


async def test_generate_comment_regenerate_flow_through_the_runner(
    container: Container,
    clock: FixedClock,
    owner,
    page: PageRecord,
    telegram: FakeTelegram,  # type: ignore[no-untyped-def]
) -> None:
    reel = await make_reel(container, page.id, S.PLANNED, clock.now() + timedelta(hours=3))
    await container.scheduler_service().tick()
    run = container.job_runner()
    while await run.run_once():
        pass
    async with container.unit_of_work() as uow:
        stored = await uow.reels.get(reel)
    assert stored is not None and stored.status is S.AWAITING_APPROVAL and stored.current_version == 1
    assert any("Approve" in b.label for c in telegram.calls for row in (c.buttons or []) for b in row)
    result = await container.reel_service().comment(owner, reel, 1, "make it shorter")
    assert isinstance(result, Ok)
    while await run.run_once():
        pass
    detail = await container.reel_service().get_detail(reel)
    assert detail is not None and detail.reel.status is S.AWAITING_APPROVAL
    assert [v.version for v in detail.versions] == [1, 2] and detail.reel.approved_version is None
    assert detail.feedback[0].applied_in_version == 2
    assert detail.versions[1].changes_summary


async def test_a_worker_limited_to_types_leaves_the_others_queued(container: Container) -> None:
    await enqueue(container, JobType.PUBLISH_REEL, key="p")
    await enqueue(container, JobType.GENERATE_REEL, key="g")
    service = container.job_service()
    claimed = await service.claim_next("studio", [JobType.GENERATE_REEL, JobType.PLAN_WEEK])
    assert claimed is not None and claimed.type is JobType.GENERATE_REEL
    assert await service.claim_next("studio", [JobType.GENERATE_REEL, JobType.PLAN_WEEK]) is None
    other = await service.claim_next("api")
    assert other is not None and other.type is JobType.PUBLISH_REEL
