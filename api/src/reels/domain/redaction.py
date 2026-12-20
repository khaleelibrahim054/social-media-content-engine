"""Secrets never reach the audit log: values under sensitive keys are replaced before storing."""

from typing import Any

REDACTED = "[redacted]"
SENSITIVE_FRAGMENTS = ("password", "token", "secret", "api_key", "apikey", "authorization", "cookie", "csrf")


def _sensitive(key: str) -> bool:
    lowered = key.lower()
    return any(fragment in lowered for fragment in SENSITIVE_FRAGMENTS)


def redact(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: REDACTED if _sensitive(str(k)) else redact(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [redact(v) for v in value]
    return value
