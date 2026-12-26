"""Route prefixes and paths — the only place a path is written."""

API_PREFIX = "/api/v1"
HEALTH_PATH = "/health"

AUTH_LOGIN_PATH = "/auth/login"
AUTH_LOGOUT_PATH = "/auth/logout"
AUTH_RESET_REQUEST_PATH = "/auth/password/reset-request"
AUTH_RESET_PATH = "/auth/password/reset"
ME_PATH = "/me"
ME_TELEGRAM_LINK_PATH = "/me/telegram-link"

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

HEALTH_INTEGRATIONS_PATH = "/health/integrations"

PAGES_PATH = "/pages"
PAGE_PATH = "/pages/{page_id}"
PAGE_ASSETS_PATH = "/pages/{page_id}/assets"
PAGE_ASSET_PATH = "/pages/{page_id}/assets/{name}"
PAGE_SLOTS_PATH = "/pages/{page_id}/slots"
PAGE_SLOT_PATH = "/pages/{page_id}/slots/{slot_id}"
PAGE_TEST_INSTAGRAM_PATH = "/pages/{page_id}/test-instagram"
PAGE_TEST_TELEGRAM_PATH = "/pages/{page_id}/test-telegram"

PAGE_PLAN_PATH = "/pages/{page_id}/plan"
PAGE_PLAN_GENERATE_PATH = "/pages/{page_id}/plan/generate"
PLAN_ITEM_PATH = "/plan-items/{item_id}"

REELS_PATH = "/reels"
REEL_PATH = "/reels/{reel_id}"
REEL_APPROVE_PATH = "/reels/{reel_id}/approve"
REEL_COMMENT_PATH = "/reels/{reel_id}/comment"
REEL_RESCHEDULE_PATH = "/reels/{reel_id}/reschedule"
REEL_DROP_PATH = "/reels/{reel_id}/drop"
REEL_RETRY_PATH = "/reels/{reel_id}/retry"
REEL_REGENERATE_PATH = "/reels/{reel_id}/regenerate"
REEL_MEDIA_PATH = "/reels/{reel_id}/versions/{version}/media"
CALENDAR_PATH = "/calendar"

JOBS_PATH = "/jobs"
JOB_RETRY_PATH = "/jobs/{job_id}/retry"
SETTINGS_PATH = "/settings"

SESSION_COOKIE_NAME = "reels_session"
CSRF_HEADER_NAME = "X-CSRF-Token"

DASHBOARD_REEL_PATH = "/reels/{reel_id}"

MEDIA_PATH = "/media/{token}"
METRICS_OVERVIEW_PATH = "/metrics/overview"
METRICS_REELS_PATH = "/metrics/reels"
