from reels.domain.page_profile import PageProfile
from reels.dtos.page import PageDto, SlotDto
from reels.repositories.page_repository import PageRecord, SlotRecord


def page_dto(page: PageRecord) -> PageDto:
    """The API view of a page: the profile in camelCase with every default filled in; the stored token is
    reported as `ig_connected`, never returned."""
    return PageDto(
        id=page.id,
        name=page.name,
        slug=page.slug,
        timezone=page.timezone,
        profile=PageProfile.model_validate(page.profile).model_dump(mode="json", by_alias=True),
        ig_user_id=page.ig_user_id,
        ig_connected=bool(page.ig_access_token_cipher and page.ig_user_id),
        ig_token_expires_at=page.ig_token_expires_at,
        telegram_chat_id=page.telegram_chat_id,
        active=page.active,
        created_at=page.created_at,
    )


def slot_dto(slot: SlotRecord) -> SlotDto:
    return SlotDto(id=slot.id, weekday=slot.weekday, local_time=slot.local_time, active=slot.active)
