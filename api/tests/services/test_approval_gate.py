from datetime import timedelta

from reels.constants.audit_actions import AuditAction
from reels.container import Container
from reels.enums.reel_status import ReelStatus as S
from reels.integrations.instagram.fake import FakeInstagram
from reels.integrations.storage.fake import FakeStorage
from reels.repositories.page_repository import PageRecord
from reels.result import Err, Ok
from tests.support.fixed_clock import FixedClock
from tests.support.reels import audit_count, make_reel

KEY = "reels/v1.mp4"


async def status_of(container: Container, reel_id) -> S:  # type: ignore[no-untyped-def]
    async with container.unit_of_work() as uow:
        reel = await uow.reels.get(reel_id)
    assert reel is not None
    return reel.status


async def test_gate_refuses_unapproved_reel(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram
) -> None:
    reel = await make_reel(container, page.id, S.AWAITING_APPROVAL, clock.now(), 1)
    result = await container.publish_service().publish(reel)
    assert isinstance(result, Err)
    assert instagram.containers_created == [] and instagram.published == []
    assert await status_of(container, reel) is S.AWAITING_APPROVAL
    assert await audit_count(container, AuditAction.REEL_PUBLISH_REFUSED) == 1


async def test_gate_refuses_when_approved_version_is_not_current(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram
) -> None:
    reel = await make_reel(
        container, page.id, S.APPROVED, clock.now(), 2, approved_version=1, approved=True, video_key=KEY
    )
    result = await container.publish_service().publish(reel)
    assert result == Err("reels.publish.not_approved")
    assert instagram.published == []
    assert await status_of(container, reel) is S.APPROVED
    assert await audit_count(container, AuditAction.REEL_PUBLISH_REFUSED) == 1


async def test_gate_refuses_when_nobody_approved(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram
) -> None:
    reel = await make_reel(
        container, page.id, S.APPROVED, clock.now(), 1, approved_version=1, approved=False, video_key=KEY
    )
    assert await container.publish_service().publish(reel) == Err("reels.publish.not_approved")
    assert instagram.published == []


async def test_dropped_reel_is_never_published(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram
) -> None:
    reel = await make_reel(
        container, page.id, S.DROPPED, clock.now(), 1, approved_version=1, approved=True, video_key=KEY
    )
    assert isinstance(await container.publish_service().publish(reel), Err)
    assert instagram.published == []


async def test_approved_reel_is_published_once(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram, storage: FakeStorage
) -> None:
    await storage.put(KEY, b"video", "video/mp4")
    reel = await make_reel(
        container, page.id, S.APPROVED, clock.now(), 1, approved_version=1, approved=True, video_key=KEY
    )
    service = container.publish_service()
    assert isinstance(await service.publish(reel), Ok)
    async with container.unit_of_work() as uow:
        stored = await uow.reels.get(reel)
    assert stored is not None
    assert stored.status is S.PUBLISHED and stored.ig_media_id and stored.permalink and stored.published_at
    assert stored.publish_key == f"{reel}:1"
    # a retry (or a duplicate job) after success never posts again
    assert isinstance(await service.publish(reel), Err)
    assert len(instagram.published) == 1


async def test_crash_after_media_id_saved_does_not_post_again(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram
) -> None:
    reel = await make_reel(
        container, page.id, S.PUBLISHING, clock.now(), 1, approved_version=1, approved=True, video_key=KEY
    )
    await container.reel_lifecycle_service().record_media(reel, "media-1", None)
    assert isinstance(await container.publish_service().publish(reel), Ok)
    assert instagram.published == [] and instagram.containers_created == []
    assert await status_of(container, reel) is S.PUBLISHED


async def test_failed_container_fails_the_reel(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram, storage: FakeStorage
) -> None:
    await storage.put(KEY, b"video", "video/mp4")
    instagram.container_error = True
    reel = await make_reel(
        container, page.id, S.APPROVED, clock.now(), 1, approved_version=1, approved=True, video_key=KEY
    )
    assert await container.publish_service().publish(reel) == Err("publish.container_failed")
    assert await status_of(container, reel) is S.FAILED
    assert instagram.published == []


async def test_missing_video_fails_the_reel(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    reel = await make_reel(container, page.id, S.APPROVED, clock.now(), 1, approved_version=1, approved=True)
    assert await container.publish_service().publish(reel) == Err("publish.no_video")
    assert await status_of(container, reel) is S.FAILED


async def test_publish_limit_is_a_retryable_error(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram, storage: FakeStorage
) -> None:
    import pytest

    from reels.integrations.errors import IntegrationError

    await storage.put(KEY, b"video", "video/mp4")
    instagram.usage = 100
    reel = await make_reel(container, page.id, S.APPROVED, clock.now() - timedelta(hours=1), 1, 1, True, KEY)
    with pytest.raises(IntegrationError):
        await container.publish_service().publish(reel)
    assert await status_of(container, reel) is S.PUBLISHING  # resumes on the job's retry
