from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AuthPolicy:
    """Auth numbers, built from `Settings` by the container so the services never read config."""

    session_ttl_hours: int
    max_failed_logins: int
    lockout_minutes: int
    reset_token_ttl_minutes: int
    login_rate_limit_attempts: int
    login_rate_limit_window_sec: int
