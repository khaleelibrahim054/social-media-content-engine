"""Refuses to start in unsafe configurations (CLAUDE.md "Settings and secrets", "Integrations")."""

from urllib.parse import urlparse

from cryptography.fernet import Fernet

from reels.config import Settings
from reels.enums.integration_mode import IntegrationMode
from reels.enums.storage_backend import StorageBackend

LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "0.0.0.0", "::1"})  # noqa: S104 - names to refuse, not binds
PLACEHOLDER_MARKERS = ("change", "placeholder", "example", "your-", "xxx", "todo")


class StartupError(Exception):
    """The configuration cannot be used; the message lists every problem."""


def _modes(settings: Settings) -> dict[str, IntegrationMode]:
    return {
        "agent": settings.agent_mode,
        "tts": settings.tts_mode,
        "renderer": settings.renderer_mode,
        "telegram": settings.telegram_mode,
        "instagram": settings.instagram_mode,
        "storage": settings.storage_mode,
    }


def _placeholder(value: str) -> bool:
    lowered = value.strip().lower()
    return not lowered or any(marker in lowered for marker in PLACEHOLDER_MARKERS)


def startup_problems(settings: Settings) -> list[str]:
    problems: list[str] = []
    modes = _modes(settings)
    if settings.is_server:
        problems += [
            f"{name.upper()}_MODE is Fake on a server"
            for name, mode in modes.items()
            if mode is IntegrationMode.FAKE
        ]
        if _placeholder(settings.app_secret_key):
            problems.append("APP_SECRET_KEY is empty or a placeholder")
        if _placeholder(settings.app_encryption_key):
            problems.append("APP_ENCRYPTION_KEY is empty or a placeholder")
        if (urlparse(settings.public_base_url).hostname or "") in LOCAL_HOSTS:
            problems.append("PUBLIC_BASE_URL points at localhost on a server")
    if settings.app_encryption_key:
        try:
            Fernet(settings.app_encryption_key.encode())
        except ValueError:
            problems.append("APP_ENCRYPTION_KEY is not a valid Fernet key")
    if modes["agent"] is IntegrationMode.LIVE and not (
        settings.anthropic_api_key or settings.claude_code_oauth_token
    ):
        problems.append("AGENT_MODE is Live but neither ANTHROPIC_API_KEY nor CLAUDE_CODE_OAUTH_TOKEN is set")
    if modes["telegram"] is IntegrationMode.LIVE and not settings.telegram_bot_token:
        problems.append("TELEGRAM_MODE is Live but TELEGRAM_BOT_TOKEN is not set")
    try:
        settings.allowed_chat_ids()
    except ValueError:
        problems.append("TELEGRAM_ALLOWED_CHAT_IDS must be comma-separated chat ids (numbers)")
    if modes["instagram"] is IntegrationMode.LIVE and not settings.app_encryption_key:
        problems.append(
            "INSTAGRAM_MODE is Live but APP_ENCRYPTION_KEY is not set (page tokens are stored encrypted)"
        )
    if (
        modes["storage"] is IntegrationMode.LIVE
        and settings.storage_backend is StorageBackend.LOCAL
        and not settings.app_secret_key
    ):
        problems.append("STORAGE_BACKEND is local but APP_SECRET_KEY is not set (it signs the media links)")
    s3_keys = settings.s3_bucket and settings.aws_access_key_id and settings.aws_secret_access_key
    if (
        modes["storage"] is IntegrationMode.LIVE
        and settings.storage_backend is StorageBackend.S3
        and not s3_keys
    ):
        problems.append("STORAGE_BACKEND is s3 but S3_BUCKET / AWS keys are not set")
    return problems


def ensure_startup_ok(settings: Settings) -> None:
    problems = startup_problems(settings)
    if problems:
        raise StartupError("Refusing to start: " + "; ".join(problems))
