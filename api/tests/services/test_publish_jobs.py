import uuid
from datetime import timedelta

import pytest

from reels.constants.audit_actions import AuditAction
from reels.container import Container
from reels.dtos.job import JobDto
from reels.enums.job_status import JobStatus
from reels.enums.job_type import JobType
from reels.enums.reel_status import ReelStatus as S
from reels.integrations.errors import InstagramRateLimitError, InstagramTokenError, IntegrationError
from reels.integrations.instagram.fake import FakeInstagram
from reels.integrations.instagram.models import ContainerStatus
from reels.integrations.storage.fake import FakeStorage
from reels.jobs.errors import JobPermanentError
from reels.jobs.publish_reel import PublishReelHandler
from reels.repositories.page_repository import PageRecord
from reels.result import Err
from tests.support.fixed_clock import FixedClock
from tests.support.reels import audit_count, make_reel

KEY = "reels/v1.mp4"


def publish_job(reel_id: uuid.UUID, now) -> JobDto:  # type: ignore[no-untyped-def]
    return JobDto(
        id=uuid.uuid4(),
        type=JobType.PUBLISH_REEL,
        payload={"reel_id": str(reel_id)},
        status=JobStatus.RUNNING,
        run_after=now,
        attempts=1,
        max_attempts=3,
        locked_by="t",
        locked_at=now,
        last_error=None,
        dedupe_key=None,
        created_at=now,
    )


async def approved(container: Container, page: PageRecord, clock: FixedClock, **kw) -> uuid.UUID:  # type: ignore[no-untyped-def]
    return await make_reel(
        container, page.id, S.APPROVED, clock.now() - timedelta(minutes=1), 1, 1, True, KEY, **kw
    )


async def reel_of(container: Container, reel_id: uuid.UUID):  # type: ignore[no-untyped-def]
    async with container.unit_of_work() as uow:
        return await uow.reels.get(reel_id)


async def test_the_publish_job_run_twice_posts_one_media(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram, storage: FakeStorage
) -> None:
    await storage.put(KEY, b"video", "video/mp4")
    reel = await approved(container, page, clock)
    handler = PublishReelHandler(container.publish_service())
    job = publish_job(reel, clock.now())
    await handler.handle(job)
    await handler.handle(job)  # a duplicate delivery is a quiet no-op, not an error
    assert len(instagram.published) == 1 and len(instagram.containers_created) == 1
    stored = await reel_of(container, reel)
    assert stored is not None and stored.status is S.PUBLISHED and stored.ig_media_id


async def test_the_container_is_sent_the_signed_url_and_caption_with_hashtags(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram, storage: FakeStorage
) -> None:
    await storage.put(KEY, b"video", "video/mp4")
    reel = await approved(container, page, clock)
    await container.publish_service().publish(reel)
    ig_user, url, caption = instagram.containers_created[0]
    assert (
        ig_user == "ig-1"
        and url.startswith("https://")
        and f"ttl={container.settings.ig_media_url_ttl_sec}" in url
    )
    assert caption == "caption v1\n\n#qa"
    assert container.settings.ig_media_url_ttl_sec >= 7200  # Instagram fetches the video itself, slowly


async def test_a_crash_after_media_publish_resumes_without_posting_again(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram, storage: FakeStorage
) -> None:
    await storage.put(KEY, b"video", "video/mp4")
    reel = await approved(container, page, clock)

    real = container.reel_lifecycle_service().record_media
    calls = {"n": 0}

    async def flaky(reel_id: uuid.UUID, media_id: str, link: str | None) -> None:
        calls["n"] += 1
        if calls["n"] == 2:  # the permalink write: the post is already live
            raise IntegrationError("crash")
        await real(reel_id, media_id, link)

    service = container.publish_service()
    service._lifecycle.record_media = flaky  # type: ignore[method-assign]
    with pytest.raises(IntegrationError, match="crash"):  # the process dies right after Instagram posted
        await service.publish(reel)
    stored = await reel_of(container, reel)
    assert stored is not None and stored.ig_media_id and stored.status is S.PUBLISHING
    service._lifecycle.record_media = real  # type: ignore[method-assign]
    await container.publish_service().publish(reel)  # the retry
    assert len(instagram.published) == 1
    stored = await reel_of(container, reel)
    assert stored is not None and stored.status is S.PUBLISHED


async def test_an_existing_container_is_reused_not_recreated(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram, storage: FakeStorage
) -> None:
    await storage.put(KEY, b"video", "video/mp4")
    reel = await approved(container, page, clock)
    existing = await instagram.create_reel_container("ig-1", "t", "u", "c")
    await container.reel_lifecycle_service().record_container(reel, existing)
    await container.publish_service().publish(reel)
    assert len(instagram.containers_created) == 1
    assert instagram.published == [("ig-1", existing)]


async def test_version_changing_between_enqueue_and_run_is_refused(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram, storage: FakeStorage
) -> None:
    await storage.put(KEY, b"video", "video/mp4")
    reel = await approved(container, page, clock)
    job = publish_job(reel, clock.now())  # enqueued while v1 was approved ...
    async with container.unit_of_work() as uow:  # ... then the owner asked for changes: v2, back in review
        await uow.reels.update(reel, status=S.AWAITING_APPROVAL, current_version=2)
        await uow.commit()
    await PublishReelHandler(container.publish_service()).handle(job)
    assert instagram.containers_created == [] and instagram.published == []
    stored = await reel_of(container, reel)
    assert stored is not None and stored.status is S.AWAITING_APPROVAL
    assert await audit_count(container, AuditAction.REEL_PUBLISH_REFUSED) == 1


async def test_version_bumped_while_still_approved_is_refused_and_fails_the_job(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram
) -> None:
    reel = await make_reel(container, page.id, S.APPROVED, clock.now(), 2, 1, True, KEY)
    with pytest.raises(JobPermanentError):
        await PublishReelHandler(container.publish_service()).handle(publish_job(reel, clock.now()))
    assert instagram.published == []


async def test_expired_token_fails_the_reel_with_a_clear_message(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram, storage: FakeStorage
) -> None:
    await storage.put(KEY, b"video", "video/mp4")
    reel = await approved(container, page, clock)

    async def expired(*_: object) -> str:
        raise InstagramTokenError("Instagram error 190")

    instagram.create_reel_container = expired  # type: ignore[method-assign]
    with pytest.raises(JobPermanentError, match="Reconnect Instagram"):
        await PublishReelHandler(container.publish_service()).handle(publish_job(reel, clock.now()))
    stored = await reel_of(container, reel)
    assert stored is not None and stored.status is S.FAILED
    assert stored.last_error is not None and "Reconnect Instagram" in stored.last_error


async def test_rate_limit_keeps_the_reel_publishing_for_a_retry(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram, storage: FakeStorage
) -> None:
    await storage.put(KEY, b"video", "video/mp4")
    reel = await approved(container, page, clock)

    async def limited(*_: object) -> int:
        raise InstagramRateLimitError("slow down")

    instagram.publishing_usage = limited  # type: ignore[method-assign]
    with pytest.raises(InstagramRateLimitError):
        await container.publish_service().publish(reel)
    stored = await reel_of(container, reel)
    assert stored is not None and stored.status is S.PUBLISHING
    del instagram.publishing_usage  # the limit lifts; the retried job publishes
    await container.publish_service().publish(reel)
    assert len(instagram.published) == 1


async def test_a_slow_container_is_retried_not_failed(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram, storage: FakeStorage
) -> None:
    await storage.put(KEY, b"video", "video/mp4")
    reel = await approved(container, page, clock)
    service = container.publish_service()
    service._poll_max = 1  # type: ignore[attr-defined]  # first poll is IN_PROGRESS in the Fake
    with pytest.raises(IntegrationError, match="still processing"):
        await service.publish(reel)
    stored = await reel_of(container, reel)
    assert stored is not None and stored.status is S.PUBLISHING and stored.ig_container_id
    service._poll_max = 5  # type: ignore[attr-defined]
    await service.publish(reel)
    assert len(instagram.containers_created) == 1 and len(instagram.published) == 1


async def test_gate_is_checked_again_just_before_media_publish(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram, storage: FakeStorage
) -> None:
    await storage.put(KEY, b"video", "video/mp4")
    reel = await approved(container, page, clock)

    async def changes_requested_while_instagram_processes(_: float) -> None:
        async with container.unit_of_work() as uow:
            await uow.reels.update(reel, status=S.AWAITING_APPROVAL, current_version=2)
            await uow.commit()

    container.sleep = changes_requested_while_instagram_processes
    service = container.publish_service()
    assert await service.publish(reel) == Err("reels.publish.not_approved")
    assert instagram.published == []  # a container was made, but never published
    stored = await reel_of(container, reel)
    assert stored is not None and stored.status is S.AWAITING_APPROVAL
    assert await audit_count(container, AuditAction.REEL_PUBLISH_REFUSED) == 1


async def test_a_container_instagram_already_published_is_never_posted_again(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram, storage: FakeStorage
) -> None:
    await storage.put(KEY, b"video", "video/mp4")
    reel = await approved(container, page, clock)
    await container.reel_lifecycle_service().record_container(reel, "fake-container-1")

    async def already_published(*_: object) -> ContainerStatus:
        return ContainerStatus.PUBLISHED

    instagram.container_status = already_published  # type: ignore[method-assign]
    result = await container.publish_service().publish(reel)
    assert result == Err("publish.possibly_posted")
    stored = await reel_of(container, reel)
    assert stored is not None and stored.status is S.FAILED and stored.ig_container_id == "fake-container-1"
    assert instagram.published == [] and instagram.containers_created == []
