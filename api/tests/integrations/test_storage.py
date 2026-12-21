import pytest

from reels.integrations.errors import IntegrationError, StorageNotFoundError
from reels.integrations.storage.fake import FakeStorage


async def test_round_trip_and_delete() -> None:
    s = FakeStorage()
    await s.put("a/b.mp4", b"data", "video/mp4")
    assert await s.exists("a/b.mp4") and await s.get("a/b.mp4") == b"data"
    await s.delete("a/b.mp4")
    await s.delete("a/b.mp4")
    assert not await s.exists("a/b.mp4")


async def test_not_found() -> None:
    with pytest.raises(StorageNotFoundError):
        await FakeStorage().get("nope")


@pytest.mark.parametrize("key", ["", "/abs", "a/../b", ".."])
async def test_bad_keys(key: str) -> None:
    s = FakeStorage()
    with pytest.raises(IntegrationError):
        await s.put(key, b"x", "text/plain")
    with pytest.raises(IntegrationError):
        await s.signed_url(key, 10)


async def test_signed_url_deterministic() -> None:
    s = FakeStorage()
    url = await s.signed_url("a/b", 7200)
    assert url.startswith("https://fake-storage.test/a/b?ttl=7200&sig=") and len(url.split("sig=")[1]) == 16
    assert url == await s.signed_url("a/b", 7200)
    assert url != await s.signed_url("a/b", 60)
