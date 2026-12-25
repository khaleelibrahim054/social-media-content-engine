"""Limits used by validation and database check constraints. Grows with each phase."""

REQUEST_ID_HEADER = "X-Request-ID"
HEALTH_DB_TIMEOUT_SEC = 3

# text
NAME_MAX_LENGTH = 120
EMAIL_MAX_LENGTH = 254
REASON_MAX_LENGTH = 500
COMMENT_MAX_LENGTH = 2000
PASSWORD_MIN_LENGTH = 10
PASSWORD_MAX_LENGTH = 200

# paging
PAGE_SIZE_DEFAULT = 50
PAGE_SIZE_MAX = 200

# auth tokens
SESSION_TOKEN_BYTES = 32
RESET_TOKEN_BYTES = 32
CSRF_TOKEN_BYTES = 32
SESSION_TOUCH_SEC = 60

# reels (check constraints)
WEEKDAY_MIN = 0
WEEKDAY_MAX = 6
REEL_LENGTH_MIN_SEC = 5
REEL_LENGTH_MAX_SEC = 90
APPROVAL_TOKEN_LENGTH = 16

# audit
AUDIT_EXPORT_MAX_ROWS = 50_000

# pages and plans
TEXT_LONG_MAX_LENGTH = 1000
HASHTAG_MAX_COUNT = 15
SLUG_PATTERN = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"
ASSET_NAME_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$"
ASSET_MAX_BYTES = 10 * 1024 * 1024
ASSET_CONTENT_TYPES = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}
PLAN_ITEM_TEXT_MAX_LENGTH = 1000

# publishing
IG_PUBLISH_LIMIT_PER_DAY = 100

# jobs
JOB_BACKOFF_MAX_SEC = 6 * 3600
JOB_ERROR_MAX_LENGTH = 2000
JOB_STALE_GRACE_SEC = 60

# telegram
TELEGRAM_CAPTION_MAX_LENGTH = 1024
TELEGRAM_TEXT_MAX_LENGTH = 4096
TELEGRAM_LIST_MAX_ITEMS = 20  # reels shown by /status and /queue
TELEGRAM_LINK_CODE_BYTES = 6
RESCHEDULE_SHIFT_DAYS = 1  # the "+1 day" button

# service result keys that mean "nothing to do" for a job (the reel moved on) rather than a failure
JOB_SKIP_KEYS = frozenset({"reels.job.skipped", "notify.skipped"})

# error text kept in last_error / messages / logs
LAST_ERROR_MAX_LENGTH = 2000
ERROR_TEXT_MAX_LENGTH = 500
AGENT_OUTPUT_PREVIEW_LENGTH = 300
JOB_CLAIM_LOCK_KEY = 7_204_001  # Postgres advisory lock id that serialises job claims

# script (spec §7 schema)
SCRIPT_SCENES_MIN = 3
SCRIPT_SCENES_MAX = 8
SCRIPT_VOICEOVER_MAX_LENGTH = 220
SCRIPT_ON_SCREEN_TEXT_MAX_LENGTH = 40
SCRIPT_CAPTION_MAX_LENGTH = 2000
SCRIPT_TITLE_MAX_LENGTH = 200
SCRIPT_ERRORS_SHOWN = 10

# generation (work files, media)
THUMBNAIL_COUNT = 3
FRAME_CHECK_RETRIES = 1
SCRIPT_RETRIES = 1
PREVIEW_AUDIO_KBPS = 96
PREVIEW_MIN_VIDEO_KBPS = 300
FFMPEG_TIMEOUT_SEC = 300
