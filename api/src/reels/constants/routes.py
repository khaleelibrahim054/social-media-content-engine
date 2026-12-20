"""Route prefixes and paths — the only place a path is written."""

API_PREFIX = "/api/v1"
HEALTH_PATH = "/health"

AUTH_LOGIN_PATH = "/auth/login"
AUTH_LOGOUT_PATH = "/auth/logout"
AUTH_RESET_REQUEST_PATH = "/auth/password/reset-request"
AUTH_RESET_PATH = "/auth/password/reset"
ME_PATH = "/me"

USERS_PATH = "/users"
USER_PATH = "/users/{user_id}"
USER_DISABLE_PATH = "/users/{user_id}/disable"
USER_ENABLE_PATH = "/users/{user_id}/enable"
USER_RESET_LINK_PATH = "/users/{user_id}/reset-link"

ROLES_PATH = "/roles"
ROLE_PATH = "/roles/{role_id}"
PERMISSIONS_PATH = "/permissions"

AUDIT_PATH = "/audit"
AUDIT_EXPORT_PATH = "/audit/export"

SESSION_COOKIE_NAME = "reels_session"
CSRF_HEADER_NAME = "X-CSRF-Token"
