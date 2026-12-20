import uuid
from typing import Any

from reels.auth.actor import Actor
from reels.constants.audit_actions import AuditAction, AuditEntity
from reels.dtos.audit import NewAuditEntry


def audit_entry(
    actor: Actor,
    action: AuditAction,
    entity_type: AuditEntity | None = None,
    entity_id: uuid.UUID | None = None,
    data: dict[str, Any] | None = None,
    reason: str | None = None,
) -> NewAuditEntry:
    return NewAuditEntry(
        actor_user_id=actor.user_id,
        actor_kind=actor.kind,
        action=action.value,
        entity_type=entity_type.value if entity_type else None,
        entity_id=entity_id,
        data={"ip": actor.ip, **(data or {})} if actor.ip else (data or {}),
        reason=reason,
    )
