from datetime import datetime
from typing import Protocol


class Clock(Protocol):
    """The single source of time. Always returns timezone-aware UTC."""

    def now(self) -> datetime: ...
