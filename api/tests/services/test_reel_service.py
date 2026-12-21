import uuid
from datetime import UTC, datetime, timedelta

from reels.auth.actor import Actor
from reels.constants.audit_actions import AuditAction
from reels.constants.permissions import Permission
from reels.container import Container
from reels.dtos.reel import ReelCreateDto
from reels.dtos.runtime_settings import RuntimeSettingsUpdateDto
from reels.enums.job_type import JobType
from reels.enums.late_approval_policy import LateApprovalPolicy
from reels.enums.reel_status import ReelStatus
from reels.repositories.page_repository import PageRecord
from reels.result import Err, Ok
from tests.services.conftest import jobs_of
from tests.support.factories import actor_with, make_user
from tests.support.fixed_clock import FixedClock
from tests.support.reels import audit_count, make_reel

NOW = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)
LATER = NOW + timedelta(hours=10)


async def status_of(container: Container, reel_id: uuid.UUID) -> ReelStatus:
    async with container.unit_of_work() as uow:
        reel = await uow.reels.get(reel_id)
    assert reel is not None
    return reel.status


async def test_approve_marks_the_current_version_approved_and_audits_it(
    container: Container, page: PageRecord, owner: Actor
) -> None:
    reel_id = await make_reel(container, page.id, ReelStatus.AWAITING_APPROVAL, LATER)
    result = await container.reel_service().approve(owner, reel_id, 1)
    assert isinstance(result, Ok) and result.value.status is ReelStatus.APPROVED
    async with container.unit_of_work() as uow:
        reel = await uow.reels.get(reel_id)
    assert reel is not None and reel.approved_version == 1 and reel.approved_by == owner.user_id
    assert await audit_count(container, AuditAction.REEL_APPROVED) == 1


async def test_approving_a_stale_version_is_refused_and_audited(
    container: Container, page: PageRecord, owner: Actor
) -> None:
    reel_id = await make_reel(container, page.id, ReelStatus.AWAITING_APPROVAL, LATER, current_version=2)
    result = await container.reel_service().approve(owner, reel_id, 1)
    assert result == Err("reels.approve.stale_version")
    assert await status_of(container, reel_id) is ReelStatus.AWAITING_APPROVAL
    assert await audit_count(container, AuditAction.REEL_REFUSED) == 1
    assert await audit_count(container, AuditAction.REEL_APPROVED) == 0


async def test_approving_needs_the_approve_permission(container: Container, page: PageRecord) -> None:
    viewer = actor_with(await make_user(container, "viewer@example.test", None), Permission.REELS_VIEW)
    reel_id = await make_reel(container, page.id, ReelStatus.AWAITING_APPROVAL, LATER)
    assert await container.reel_service().approve(viewer, reel_id, 1) == Err("auth.forbidden")
    assert await container.reel_service().approve(Actor.system(), reel_id, 1) == Err("auth.forbidden")
    assert await status_of(container, reel_id) is ReelStatus.AWAITING_APPROVAL


async def test_approving_a_reel_that_is_not_awaiting_approval_is_illegal(
    container: Container, page: PageRecord, owner: Actor
) -> None:
    reel_id = await make_reel(container, page.id, ReelStatus.GENERATING, LATER)
    assert await container.reel_service().approve(owner, reel_id, 1) == Err("reels.transition.illegal")


async def test_late_approval_moves_to_the_next_free_slot_by_default(
    container: Container, page: PageRecord, owner: Actor
) -> None:
    reel_id = await make_reel(container, page.id, ReelStatus.AWAITING_APPROVAL, NOW - timedelta(hours=2))
    result = await container.reel_service().approve(owner, reel_id, 1)
    assert isinstance(result, Ok)
    assert result.value.scheduled_at == datetime(2026, 1, 5, 14, 0, tzinfo=UTC)  # Monday 19:30 IST


async def test_late_approval_can_publish_immediately_by_setting(
    container: Container, page: PageRecord, owner: Actor
) -> None:
    await container.settings_service().update(
        owner, RuntimeSettingsUpdateDto(late_approval_policy=LateApprovalPolicy.IMMEDIATELY)
    )
    reel_id = await make_reel(container, page.id, ReelStatus.AWAITING_APPROVAL, NOW - timedelta(hours=2))
    result = await container.reel_service().approve(owner, reel_id, 1)
    assert isinstance(result, Ok) and result.value.scheduled_at == NOW


async def test_a_comment_stores_feedback_and_regenerates(
    container: Container, page: PageRecord, owner: Actor
) -> None:
    reel_id = await make_reel(container, page.id, ReelStatus.AWAITING_APPROVAL, LATER)
    result = await container.reel_service().comment(owner, reel_id, 1, "  Shorter hook please ")
    assert isinstance(result, Ok) and result.value.status is ReelStatus.REGENERATING
    detail = await container.reel_service().get_detail(reel_id)
    assert detail is not None
    assert [f.comment for f in detail.feedback] == ["Shorter hook please"]
    assert [j.type for j in await jobs_of(container, JobType.REGENERATE_REEL)] == [JobType.REGENERATE_REEL]
    assert await audit_count(container, AuditAction.REEL_COMMENTED) == 1


async def test_comment_on_an_old_version_or_empty_comment_is_refused(
    container: Container, page: PageRecord, owner: Actor
) -> None:
    reel_id = await make_reel(container, page.id, ReelStatus.AWAITING_APPROVAL, LATER, current_version=2)
    assert await container.reel_service().comment(owner, reel_id, 1, "x") == Err(
        "reels.comment.stale_version"
    )
    assert await container.reel_service().comment(owner, reel_id, 2, "  ") == Err("reels.comment.empty")
    assert await status_of(container, reel_id) is ReelStatus.AWAITING_APPROVAL
    assert await jobs_of(container, JobType.REGENERATE_REEL) == []


async def test_a_comment_on_an_approved_reel_is_refused_it_must_be_regenerated_explicitly(
    container: Container, page: PageRecord, owner: Actor
) -> None:
    reel_id = await make_reel(
        container, page.id, ReelStatus.APPROVED, LATER, approved_version=1, approved=True
    )
    assert await container.reel_service().comment(owner, reel_id, 1, "x") == Err("reels.transition.illegal")


async def test_regenerate_clears_an_existing_approval_and_keeps_the_reason_as_feedback(
    container: Container, page: PageRecord, owner: Actor
) -> None:
    reel_id = await make_reel(
        container, page.id, ReelStatus.APPROVED, LATER, approved_version=1, approved=True
    )
    assert await container.reel_service().regenerate(owner, reel_id, " ") == Err("reels.reason_required")
    result = await container.reel_service().regenerate(owner, reel_id, "Wrong price in the offer")
    assert isinstance(result, Ok) and result.value.status is ReelStatus.REGENERATING
    assert result.value.approved_version is None
    detail = await container.reel_service().get_detail(reel_id)
    assert detail is not None and detail.feedback[0].comment == "Wrong price in the offer"
    assert await audit_count(container, AuditAction.REEL_REGENERATE_REQUESTED) == 1


async def test_reschedule_to_a_time_or_the_next_free_slot(
    container: Container, page: PageRecord, owner: Actor
) -> None:
    reel_id = await make_reel(container, page.id, ReelStatus.AWAITING_APPROVAL, LATER)
    service = container.reel_service()
    target = NOW + timedelta(days=3)
    result = await service.reschedule(owner, reel_id, target, False)
    assert isinstance(result, Ok) and result.value.scheduled_at == target
    result = await service.reschedule(owner, reel_id, None, True)
    assert isinstance(result, Ok) and result.value.scheduled_at == datetime(2026, 1, 5, 14, 0, tzinfo=UTC)
    assert await audit_count(container, AuditAction.REEL_RESCHEDULED) == 2


async def test_reschedule_rules(
    container: Container, page: PageRecord, owner: Actor, clock: FixedClock
) -> None:
    service = container.reel_service()
    reel_id = await make_reel(container, page.id, ReelStatus.AWAITING_APPROVAL, LATER)
    other = await make_reel(container, page.id, ReelStatus.PLANNED, NOW + timedelta(days=2))
    assert await service.reschedule(owner, reel_id, NOW - timedelta(hours=1), False) == Err(
        "reels.invalid_time"
    )
    assert await service.reschedule(owner, reel_id, datetime(2026, 2, 1), False) == Err("reels.invalid_time")
    assert await service.reschedule(owner, reel_id, None, False) == Err("reels.reschedule.choose_one")
    assert await service.reschedule(owner, reel_id, NOW + timedelta(days=1), True) == Err(
        "reels.reschedule.choose_one"
    )
    assert await service.reschedule(owner, reel_id, NOW + timedelta(days=2), False) == Err("reels.slot_taken")
    publishing = await make_reel(container, page.id, ReelStatus.PUBLISHING, NOW + timedelta(days=9))
    assert await service.reschedule(owner, publishing, NOW + timedelta(days=10), False) == Err(
        "reels.transition.illegal"
    )
    assert other is not None


async def test_drop_needs_a_reason_and_is_final(container: Container, page: PageRecord, owner: Actor) -> None:
    reel_id = await make_reel(container, page.id, ReelStatus.AWAITING_APPROVAL, LATER)
    service = container.reel_service()
    assert await service.drop(owner, reel_id, " ") == Err("reels.reason_required")
    result = await service.drop(owner, reel_id, "Offer ended")
    assert isinstance(result, Ok) and result.value.status is ReelStatus.DROPPED
    assert await audit_count(container, AuditAction.REEL_DROPPED) == 1
    assert await service.drop(owner, reel_id, "again") == Err("reels.transition.illegal")
    published = await make_reel(container, page.id, ReelStatus.PUBLISHED, NOW - timedelta(days=1))
    assert await service.drop(owner, published, "too late") == Err("reels.transition.illegal")


async def test_retry_returns_a_failed_reel_to_its_step_and_queues_that_step(
    container: Container, page: PageRecord, owner: Actor
) -> None:
    service = container.reel_service()
    never_generated = await make_reel(container, page.id, ReelStatus.FAILED, LATER, current_version=0)
    result = await service.retry(owner, never_generated)
    assert isinstance(result, Ok) and result.value.status is ReelStatus.GENERATING
    failed_publish = await make_reel(
        container, page.id, ReelStatus.FAILED, NOW + timedelta(days=2), approved_version=1, approved=True
    )
    result = await service.retry(owner, failed_publish)
    assert isinstance(result, Ok) and result.value.status is ReelStatus.PUBLISHING
    failed_regen = await make_reel(
        container, page.id, ReelStatus.FAILED, NOW + timedelta(days=3), current_version=2
    )
    result = await service.retry(owner, failed_regen)
    assert isinstance(result, Ok) and result.value.status is ReelStatus.REGENERATING
    queued = {j.type for j in await jobs_of(container)}
    assert queued == {JobType.GENERATE_REEL, JobType.PUBLISH_REEL, JobType.REGENERATE_REEL}


async def test_retry_checks_the_permission_of_the_failed_step(container: Container, page: PageRecord) -> None:
    user = await make_user(container, "regen@example.test", None)
    only_regen = actor_with(user, Permission.REELS_REGENERATE)
    failed_publish = await make_reel(
        container, page.id, ReelStatus.FAILED, LATER, approved_version=1, approved=True
    )
    assert await container.reel_service().retry(only_regen, failed_publish) == Err("auth.forbidden")
    failed_generation = await make_reel(container, page.id, ReelStatus.FAILED, LATER, current_version=0)
    assert isinstance(await container.reel_service().retry(only_regen, failed_generation), Ok)
    awaiting = await make_reel(container, page.id, ReelStatus.AWAITING_APPROVAL, LATER)
    full = actor_with(user, *Permission)
    assert await container.reel_service().retry(full, awaiting) == Err("reels.transition.illegal")


async def test_create_a_reel_from_a_manual_brief_in_the_next_free_slot(
    container: Container, page: PageRecord, owner: Actor
) -> None:
    result = await container.reel_service().create(
        owner, ReelCreateDto(page_id=page.id, title="Onam payasam")
    )
    assert isinstance(result, Ok)
    assert result.value.status is ReelStatus.PLANNED
    assert result.value.scheduled_at == datetime(2026, 1, 5, 14, 0, tzinfo=UTC)
    second = await container.reel_service().create(owner, ReelCreateDto(page_id=page.id, title="Second"))
    assert isinstance(second, Ok) and second.value.scheduled_at == datetime(2026, 1, 7, 14, 0, tzinfo=UTC)
    assert await audit_count(container, AuditAction.REEL_CREATED) == 2


async def test_create_refuses_unknown_pages_taken_slots_and_missing_permission(
    container: Container, page: PageRecord, owner: Actor
) -> None:
    service = container.reel_service()
    assert await service.create(owner, ReelCreateDto(page_id=uuid.uuid4(), title="x")) == Err(
        "pages.not_found"
    )
    first = await service.create(owner, ReelCreateDto(page_id=page.id, title="a"))
    assert isinstance(first, Ok)
    taken = ReelCreateDto(page_id=page.id, title="b", scheduled_at=first.value.scheduled_at)
    assert await service.create(owner, taken) == Err("reels.slot_taken")
    reviewer = actor_with(await make_user(container, "r@example.test", None), Permission.REELS_VIEW)
    assert await service.create(reviewer, ReelCreateDto(page_id=page.id, title="c")) == Err("auth.forbidden")


async def test_create_in_a_page_without_slots_needs_an_explicit_time(
    container: Container, owner: Actor
) -> None:
    from tests.support.reels import make_page

    bare = await make_page(container, slug="no-slots", slots=[])
    assert await container.reel_service().create(owner, ReelCreateDto(page_id=bare.id, title="x")) == Err(
        "reels.no_free_slot"
    )


async def test_detail_lists_versions_feedback_and_the_audit_timeline(
    container: Container, page: PageRecord, owner: Actor
) -> None:
    reel_id = await make_reel(container, page.id, ReelStatus.AWAITING_APPROVAL, LATER)
    await container.reel_service().comment(owner, reel_id, 1, "Make it shorter")
    detail = await container.reel_service().get_detail(reel_id)
    assert detail is not None
    assert [v.version for v in detail.versions] == [1]
    assert detail.reel.status is ReelStatus.REGENERATING
    assert [e.action for e in detail.timeline] == [AuditAction.REEL_COMMENTED.value]
    assert await container.reel_service().get_detail(uuid.uuid4()) is None


async def test_overdue_is_derived_from_status_and_slot(container: Container, page: PageRecord) -> None:
    late = await make_reel(container, page.id, ReelStatus.AWAITING_APPROVAL, NOW - timedelta(hours=1))
    fine = await make_reel(container, page.id, ReelStatus.AWAITING_APPROVAL, NOW + timedelta(days=1))
    approved = await make_reel(
        container, page.id, ReelStatus.APPROVED, NOW - timedelta(hours=1), approved_version=1, approved=True
    )
    from reels.dtos.reel import ReelFilter

    items = {r.id: r for r in (await container.reel_service().list_reels(ReelFilter())).items}
    assert items[late].overdue and not items[fine].overdue and not items[approved].overdue


async def test_calendar_hides_dropped_reels_and_filters_by_range(
    container: Container, page: PageRecord
) -> None:
    inside = await make_reel(container, page.id, ReelStatus.PLANNED, NOW + timedelta(days=1))
    await make_reel(container, page.id, ReelStatus.DROPPED, NOW + timedelta(days=2))
    await make_reel(container, page.id, ReelStatus.PLANNED, NOW + timedelta(days=30))
    items = await container.reel_service().calendar(NOW, NOW + timedelta(days=7), page.id)
    assert [i.reel_id for i in items] == [inside]


async def test_media_urls_are_signed_and_only_for_existing_versions(
    container: Container, page: PageRecord
) -> None:
    reel_id = await make_reel(
        container, page.id, ReelStatus.AWAITING_APPROVAL, LATER, video_key="reels/x/v1.mp4"
    )
    ok = await container.reel_service().media_urls(reel_id, 1)
    assert isinstance(ok, Ok) and ok.value.video_url and "sig=" in ok.value.video_url
    assert ok.value.preview_url is None
    assert await container.reel_service().media_urls(reel_id, 9) == Err("reels.version_not_found")
    assert await container.reel_service().media_urls(uuid.uuid4(), 1) == Err("reels.not_found")
