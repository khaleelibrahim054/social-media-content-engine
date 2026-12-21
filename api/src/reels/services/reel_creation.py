import uuid
from datetime import datetime
from typing import Any

from reels.auth.actor import Actor
from reels.constants.audit_actions import AuditAction, AuditEntity
from reels.enums.reel_status import ReelStatus
from reels.repositories.unit_of_work import UnitOfWork
from reels.services.audit_entries import audit_entry


async def create_reel(
    uow: UnitOfWork,
    actor: Actor,
    page_id: uuid.UUID,
    title: str,
    brief: dict[str, Any],
    scheduled_at: datetime,
    plan_item_id: uuid.UUID | None,
) -> uuid.UUID:
    """A new PLANNED reel (the start of the state machine) plus its audit row. The caller commits."""
    reel_id = await uow.reels.add(
        page_id=page_id,
        plan_item_id=plan_item_id,
        title=title,
        brief=brief,
        status=ReelStatus.PLANNED,
        scheduled_at=scheduled_at,
        current_version=0,
        approved_version=None,
        approved_by=None,
        last_error=None,
    )
    data = {
        "page_id": str(page_id),
        "scheduled_at": scheduled_at.isoformat(),
        "plan_item_id": str(plan_item_id or ""),
    }
    await uow.audit.add(audit_entry(actor, AuditAction.REEL_CREATED, AuditEntity.REEL, reel_id, data))
    return reel_id
