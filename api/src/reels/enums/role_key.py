from enum import StrEnum


class RoleKey(StrEnum):
    OWNER = "owner"
    REVIEWER = "reviewer"


LABELS: dict[RoleKey, str] = {
    RoleKey.OWNER: "enum.role_key.owner",
    RoleKey.REVIEWER: "enum.role_key.reviewer",
}
