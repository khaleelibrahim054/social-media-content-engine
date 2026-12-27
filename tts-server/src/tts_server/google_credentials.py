"""Service-account credentials for Google Cloud TTS: a JSON key file -> short-lived OAuth token.

`google-auth` is imported lazily so it is only needed when GOOGLE_TTS_CREDENTIALS_FILE is used.
"""

from collections.abc import Callable
from pathlib import Path
from typing import Any

SCOPE = "https://www.googleapis.com/auth/cloud-platform"

TokenProvider = Callable[[], str]


def service_account_token_provider(path: str) -> TokenProvider:
    if not Path(path).is_file():
        raise FileNotFoundError(f"GOOGLE_TTS_CREDENTIALS_FILE not found or not readable: {path}")
    from google.auth.transport.requests import Request
    from google.oauth2 import service_account

    credentials: Any = service_account.Credentials.from_service_account_file(path, scopes=[SCOPE])

    def token() -> str:
        if not credentials.valid:
            credentials.refresh(Request())
        return str(credentials.token)

    return token
