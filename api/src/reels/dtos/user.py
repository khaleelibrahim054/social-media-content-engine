import uuid
from datetime import datetime

from pydantic import Field

from reels.constants.limits import EMAIL_MAX_LENGTH, NAME_MAX_LENGTH, REASON_MAX_LENGTH
from reels.dtos.base import CamelModel
from reels.dtos.role import RoleSummaryDto
from reels.enums.user_status import UserStatus


class UserDto(CamelModel):
    id: uuid.UUID
    email: str
    name: str
    status: UserStatus
    roles: list[RoleSummaryDto]
    telegram_linked: bool
    locked_until: datetime | None
    created_at: datetime


class UserRecord(CamelModel):
    """Repository read model including credentials — never returned by the API."""

    id: uuid.UUID
    email: str
    name: str
    status: UserStatus
    password_hash: str | None
    failed_logins: int
    locked_until: datetime | None
    telegram_user_id: int | None
    created_at: datetime


class UserCreateDto(CamelModel):
    email: str = Field(min_length=3, max_length=EMAIL_MAX_LENGTH)
    name: str = Field(min_length=1, max_length=NAME_MAX_LENGTH)
    role_ids: list[uuid.UUID] = Field(default_factory=list)


class UserUpdateDto(CamelModel):
    name: str | None = Field(default=None, min_length=1, max_length=NAME_MAX_LENGTH)
    role_ids: list[uuid.UUID] | None = None


class DisableUserDto(CamelModel):
    reason: str | None = Field(default=None, max_length=REASON_MAX_LENGTH)


class ResetLinkDto(CamelModel):
    """The one-time token is returned exactly once, to the user who asked for it."""

    user: UserDto
    token: str
    expires_at: datetime


def user_dto(record: UserRecord, roles: list[RoleSummaryDto]) -> UserDto:
    return UserDto(
        id=record.id,
        email=record.email,
        name=record.name,
        status=record.status,
        roles=roles,
        telegram_linked=record.telegram_user_id is not None,
        locked_until=record.locked_until,
        created_at=record.created_at,
    )
