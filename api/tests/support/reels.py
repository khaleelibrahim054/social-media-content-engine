"""Builders for pages and reels straight in the database (the services are what tests exercise)."""

import uuid
from datetime import datetime, time
from typing import Any

from reels.constants.audit_actions import AuditAction
from reels.container import Container
from reels.domain.token_cipher import TokenCipher
from reels.dtos.audit import AuditFilter
from reels.dtos.user import UserRecord
from reels.enums.reel_status import ReelStatus
from reels.repositories.page_repository import PageRecord
from tests.support.factories import OWNER_EMAIL, make_user

APPROVER_EMAIL = "approver@example.test"
QA = "[Claude QA] "
PROFILE: dict[str, Any] = {
    "about": "Home bakery in Thrissur",
    "audience": "Young families",
    "tone": "warm, playful",
    "allow_manglish_words": True,
    "brand": {"primary": "#C2410C", "secondary": "#FEF3C7", "font": "Manjari"},
    "voice": {"name": "Thara", "default_emotion": "happy", "style": None},
    "cta": "DM us",
    "content_pillars": ["offers"],
    "do_not": [],
    "hashtags_base": ["#thrissur"],
    "reel_length_sec": {"min": 20, "max": 40},
    "assets": [],
}
MWF = [(0, time(19, 30)), (2, time(19, 30)), (4, time(19, 30))]


async def make_page(
    container: Container,
    slug: str = "qa-bakes",
    timezone: str = "Asia/Kolkata",
    slots: list[tuple[int, time]] | None = None,
    telegram_chat_id: int | None = 4242,
    instagram: bool = True,
) -> PageRecord:
    cipher = TokenCipher(container.settings.app_encryption_key)
    async with container.unit_of_work() as uow:
        page_id = await uow.pages.add(QA + slug, slug, timezone, dict(PROFILE))
        for weekday, at in MWF if slots is None else slots:
            await uow.pages.add_slot(page_id, weekday, at)
        values: dict[str, object] = {"telegram_chat_id": telegram_chat_id}
        if instagram:
            values.update(ig_user_id="ig-1", ig_access_token=cipher.encrypt("token-1"))
        await uow.pages.update(page_id, **values)
        await uow.commit()
        page = await uow.pages.get(page_id)
    assert page is not None
    return page


async def _approver(container: Container) -> UserRecord:
    """The one shared approver: reels in a test reuse it instead of creating the same email twice."""
    async with container.unit_of_work() as uow:
        existing = await uow.users.get_by_email(APPROVER_EMAIL)
    return existing or await make_user(container, APPROVER_EMAIL)


async def make_reel(
    container: Container,
    page_id: uuid.UUID,
    status: ReelStatus,
    scheduled_at: datetime,
    current_version: int | None = None,
    approved_version: int | None = None,
    approved: bool = False,
    video_key: str | None = None,
    title: str = QA + "reel",
) -> uuid.UUID:
    """A reel in `status` with a version row per version (inserted directly: nothing to transition from)."""
    if current_version is None:
        current_version = 0 if status in (ReelStatus.PLANNED,) else 1
    approver = await _approver(container) if approved else None
    async with container.unit_of_work() as uow:
        reel_id = await uow.reels.add(
            page_id=page_id,
            plan_item_id=None,
            title=title,
            brief={"title": title, "goal": "g", "hook": "h", "topic": "t", "length_sec": 30},
            status=status,
            scheduled_at=scheduled_at,
            current_version=current_version,
            approved_version=approved_version,
            approved_by=approver.id if approver else None,
            last_error="boom" if status is ReelStatus.FAILED else None,
        )
        from reels.dtos.generation import GeneratedMedia

        for version in range(1, current_version + 1):
            media = GeneratedMedia(video_key=video_key) if video_key else None
            await uow.reels.add_version(
                reel_id, version, {"scenes": [{"n": 1}]}, f"caption v{version}", ["#qa"], media=media
            )
        await uow.commit()
    return reel_id


async def audit_count(container: Container, action: AuditAction) -> int:
    return (await container.audit_service().search(AuditFilter(action=action.value))).total


async def owner(container: Container):  # noqa: ANN201
    from tests.support.factories import full_actor

    return full_actor(await make_user(container, OWNER_EMAIL))
