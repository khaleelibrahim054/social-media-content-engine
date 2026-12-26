"""Instagram Graph API facts: error codes, field and metric names (spec §8)."""

TOKEN_ERROR_CODES = frozenset({102, 190})  # expired / invalid / revoked access token
RATE_LIMIT_ERROR_CODES = frozenset({4, 17, 32, 341, 613, 80002, 80004})
RATE_LIMIT_USAGE_FIELDS = "quota_usage,config"
INSIGHT_METRICS = ("views", "reach", "likes", "comments", "shares", "saved", "reels_skip_rate")
MEDIA_TYPE_REELS = "REELS"
TOKEN_REFRESH_GRANT = "ig_refresh_token"
