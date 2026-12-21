class IntegrationError(Exception):
    """An external integration failed."""


class IntegrationDisabledError(IntegrationError):
    """The integration is switched Off."""

    def __init__(self, name: str) -> None:
        super().__init__(f"integration '{name}' is disabled")
        self.name = name


class StorageNotFoundError(IntegrationError):
    """The storage key does not exist."""
