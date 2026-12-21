import pytest

from reels.integrations.disabled import Disabled
from reels.integrations.errors import IntegrationDisabledError


async def test_every_method_raises() -> None:
    d = Disabled("telegram")
    with pytest.raises(IntegrationDisabledError, match="telegram"):
        await d.send_message(1, "x")
    with pytest.raises(IntegrationDisabledError):
        await d.anything()
