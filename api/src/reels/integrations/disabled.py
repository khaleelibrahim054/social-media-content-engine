from collections.abc import Awaitable, Callable
from typing import Any

from reels.integrations.errors import IntegrationDisabledError


class Disabled:
    """Stand-in for an integration whose mode is Off: every method raises."""

    def __init__(self, name: str) -> None:
        self._name = name

    def __getattr__(self, attr: str) -> Callable[..., Awaitable[Any]]:
        if attr.startswith("__"):
            raise AttributeError(attr)
        name = self._name

        async def _disabled(*args: Any, **kwargs: Any) -> Any:
            raise IntegrationDisabledError(name)

        return _disabled
