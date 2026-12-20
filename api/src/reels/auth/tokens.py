import hashlib
import secrets


def new_token(nbytes: int) -> str:
    return secrets.token_urlsafe(nbytes)


def hash_token(token: str) -> str:
    """SHA-256 hex digest — the only form in which session and reset tokens are stored."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
