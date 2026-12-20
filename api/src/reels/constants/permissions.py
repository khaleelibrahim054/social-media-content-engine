"""Permission keys (`module:action`) — the catalogue. The Owner role gets every member automatically."""

from enum import StrEnum


class Permission(StrEnum):
    PAGES_VIEW = "pages:view"
    PAGES_MANAGE = "pages:manage"
    PLANS_MANAGE = "plans:manage"
    REELS_VIEW = "reels:view"
    REELS_APPROVE = "reels:approve"
    REELS_COMMENT = "reels:comment"
    REELS_RESCHEDULE = "reels:reschedule"
    REELS_DROP = "reels:drop"
    REELS_REGENERATE = "reels:regenerate"
    REELS_PUBLISH_RETRY = "reels:publish_retry"
    METRICS_VIEW = "metrics:view"
    USERS_MANAGE = "users:manage"
    ROLES_MANAGE = "roles:manage"
    AUDIT_VIEW = "audit:view"
    SETTINGS_MANAGE = "settings:manage"


PERMISSION_LABELS: dict[Permission, str] = {p: f"permission.{p.value.replace(':', '.')}" for p in Permission}

REVIEWER_PERMISSIONS: frozenset[Permission] = frozenset(
    {
        Permission.PAGES_VIEW,
        Permission.REELS_VIEW,
        Permission.REELS_APPROVE,
        Permission.REELS_COMMENT,
        Permission.METRICS_VIEW,
    }
)


def all_permissions() -> frozenset[Permission]:
    """Every permission in the catalogue (what the Owner role holds)."""
    return frozenset(Permission)
