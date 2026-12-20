import uuid
from datetime import datetime

from pydantic import Field

from reels.constants.limits import EMAIL_MAX_LENGTH, PASSWORD_MAX_LENGTH
from reels.dtos.base import CamelModel
from reels.dtos.user import UserDto
from reels.enums.actor_kind import ActorKind


class LoginDto(CamelModel):
    email: str = Field(min_length=1, max_length=EMAIL_MAX_LENGTH)
    password: str = Field(min_length=1, max_length=PASSWORD_MAX_LENGTH)


class ResetRequestDto(CamelModel):
    email: str = Field(min_length=1, max_length=EMAIL_MAX_LENGTH)


class ResetPasswordDto(CamelModel):
    token: str = Field(min_length=1, max_length=200)
    password: str = Field(min_length=1, max_length=PASSWORD_MAX_LENGTH)


class MeDto(CamelModel):
    user: UserDto
    permissions: list[str]
    csrf_token: str


class SessionRecord(CamelModel):
    id: uuid.UUID
    user_id: uuid.UUID
    csrf_token: str
    expires_at: datetime
    last_seen_at: datetime


class LoginResult(CamelModel):
    """What a successful sign-in hands the router: the raw cookie token plus the `me` payload."""

    session_token: str
    max_age_sec: int
    me: MeDto


class ActorDto(CamelModel):
    user_id: uuid.UUID | None
    kind: ActorKind


class ResetTokenRecord(CamelModel):
    id: uuid.UUID
    user_id: uuid.UUID
    expires_at: datetime
    used_at: datetime | None
