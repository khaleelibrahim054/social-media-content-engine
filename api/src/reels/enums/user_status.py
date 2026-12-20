from enum import StrEnum


class UserStatus(StrEnum):
    INVITED = "Invited"
    ACTIVE = "Active"
    DISABLED = "Disabled"


LABELS: dict[UserStatus, str] = {
    UserStatus.INVITED: "enum.user_status.invited",
    UserStatus.ACTIVE: "enum.user_status.active",
    UserStatus.DISABLED: "enum.user_status.disabled",
}
