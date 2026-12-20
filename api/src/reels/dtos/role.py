import uuid

from pydantic import Field

from reels.constants.limits import NAME_MAX_LENGTH
from reels.dtos.base import CamelModel
from reels.enums.role_key import RoleKey


class RoleSummaryDto(CamelModel):
    id: uuid.UUID
    name: str
    system_key: RoleKey | None


class RoleDto(CamelModel):
    id: uuid.UUID
    name: str
    system_key: RoleKey | None
    description: str
    permissions: list[str]
    user_count: int


class RoleWriteDto(CamelModel):
    name: str = Field(min_length=1, max_length=NAME_MAX_LENGTH)
    description: str = ""
    permissions: list[str] = Field(default_factory=list)


class PermissionDto(CamelModel):
    key: str
    label_key: str
