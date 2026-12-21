from datetime import datetime

from reels.dtos.reel import ReelDto
from reels.enums.reel_status import ReelStatus
from reels.repositories.reel_repository import ReelRecord

WAITING_FOR_APPROVAL = frozenset({ReelStatus.AWAITING_APPROVAL, ReelStatus.CHANGES_REQUESTED})


def reel_dto(reel: ReelRecord, page_name: str, now: datetime) -> ReelDto:
    return ReelDto(
        id=reel.id,
        page_id=reel.page_id,
        page_name=page_name,
        title=reel.title,
        status=reel.status,
        scheduled_at=reel.scheduled_at,
        current_version=reel.current_version,
        approved_version=reel.approved_version,
        approved_at=reel.approved_at,
        published_at=reel.published_at,
        permalink=reel.permalink,
        last_error=reel.last_error,
        overdue=reel.status in WAITING_FOR_APPROVAL and reel.scheduled_at < now,  # derived, never stored
    )
