import uuid
from datetime import datetime
from typing import Any

from pydantic import Field

from reels.constants.limits import PAGE_SIZE_DEFAULT, PAGE_SIZE_MAX
from reels.dtos.base import CamelModel
from reels.enums.actor_kind import ActorKind


class AuditEntryDto(CamelModel):
    id: uuid.UUID
    created_at: datetime
    actor_user_id: uuid.UUID | None
    actor_name: str | None
    actor_kind: ActorKind
    action: str
    entity_type: str | None
    entity_id: uuid.UUID | None
    data: dict[str, Any]
    reason: str | None


class AuditFilter(CamelModel):
    action: str | None = None
    actor_user_id: uuid.UUID | None = None
    entity_type: str | None = None
    entity_id: uuid.UUID | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    limit: int = Field(default=PAGE_SIZE_DEFAULT, ge=1, le=PAGE_SIZE_MAX)
    offset: int = Field(default=0, ge=0)


class AuditPageDto(CamelModel):
    items: list[AuditEntryDto]
    total: int


class NewAuditEntry(CamelModel):
    """What a service hands the audit repository. `data` is redacted before it is stored."""

    actor_user_id: uuid.UUID | None = None
    actor_kind: ActorKind
    action: str
    entity_type: str | None = None
    entity_id: uuid.UUID | None = None
    data: dict[str, Any] = Field(default_factory=dict)
    reason: str | None = None
