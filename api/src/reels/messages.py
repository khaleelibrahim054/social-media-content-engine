"""API message lookup: a locale key → the English text shown to the user (never the raw key)."""

import json
from functools import lru_cache
from pathlib import Path

LOCALE_FILE = Path(__file__).parent / "locales" / "en.json"
FALLBACK_KEY = "error.unexpected"


@lru_cache
def _messages() -> dict[str, str]:
    data: dict[str, str] = json.loads(LOCALE_FILE.read_text(encoding="utf-8"))
    return data


def message_for(key: str) -> str:
    messages = _messages()
    return messages.get(key) or messages[FALLBACK_KEY]
