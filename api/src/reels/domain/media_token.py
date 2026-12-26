"""Signed, expiring media links (local storage): `<base64url(expiry|key)>.<hmac>`; the secret is injected."""

import base64
import binascii
import hashlib
import hmac
from datetime import datetime

from reels.constants.limits import MEDIA_TOKEN_SEPARATOR

_FIELD = "|"


def _mac(secret: str, body: str) -> str:
    return hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()


def sign_media_key(key: str, expires_at: datetime, secret: str) -> str:
    body = base64.urlsafe_b64encode(f"{int(expires_at.timestamp())}{_FIELD}{key}".encode()).decode()
    return f"{body}{MEDIA_TOKEN_SEPARATOR}{_mac(secret, body)}"


def verify_media_token(token: str, now: datetime, secret: str) -> str | None:
    """The storage key a valid, unexpired token grants access to — otherwise None."""
    body, sep, mac = token.partition(MEDIA_TOKEN_SEPARATOR)
    if not sep or not secret or not hmac.compare_digest(mac, _mac(secret, body)):
        return None
    try:
        expiry, _, key = base64.urlsafe_b64decode(body.encode()).decode().partition(_FIELD)
        expires = int(expiry)
    except (ValueError, binascii.Error):
        return None
    return key if key and now.timestamp() < expires else None
