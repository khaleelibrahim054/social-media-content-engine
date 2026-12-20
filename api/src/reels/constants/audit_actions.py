"""Audit action keys — every state change, refusal and override is recorded under one of these."""

from enum import StrEnum


class AuditAction(StrEnum):
    AUTH_SIGN_IN = "auth.sign_in"
    AUTH_SIGN_IN_FAILED = "auth.sign_in_failed"
    AUTH_SIGN_OUT = "auth.sign_out"
    AUTH_LOCKED = "auth.locked"
    AUTH_PERMISSION_DENIED = "auth.permission_denied"
    AUTH_CSRF_REJECTED = "auth.csrf_rejected"
    AUTH_PASSWORD_RESET_REQUESTED = "auth.password_reset_requested"
    AUTH_PASSWORD_RESET = "auth.password_reset"
    USER_CREATED = "user.created"
    USER_UPDATED = "user.updated"
    USER_DISABLED = "user.disabled"
    USER_ENABLED = "user.enabled"
    USER_RESET_LINK_ISSUED = "user.reset_link_issued"
    ROLE_CREATED = "role.created"
    ROLE_UPDATED = "role.updated"
    ROLE_DELETED = "role.deleted"
    AUDIT_EXPORTED = "audit.exported"
    SYSTEM_SEEDED = "system.seeded"


AUDIT_ACTION_LABELS: dict[AuditAction, str] = {
    a: f"audit.action.{a.value.replace('.', '_')}" for a in AuditAction
}


class AuditEntity(StrEnum):
    """What an audit row is about (`entity_type`)."""

    USER = "user"
    ROLE = "role"
    PAGE = "page"
