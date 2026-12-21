import pytest

from reels.integrations.errors import IntegrationError
from reels.integrations.instagram.fake import FakeInstagram
from reels.integrations.instagram.models import ContainerStatus


async def test_poll_then_finish_then_publish() -> None:
    ig = FakeInstagram()
    c = await ig.create_reel_container("u1", "tok", "https://x/v.mp4", "cap")
    assert c == "fake-container-1" and ig.containers_created
    assert await ig.container_status("tok", c) == ContainerStatus.IN_PROGRESS
    assert await ig.container_status("tok", c) == ContainerStatus.FINISHED
    media = await ig.publish("u1", "tok", c)
    assert media == "fake-media-1" and ig.published == [("u1", c)]
    assert await ig.permalink("tok", media) == "https://www.instagram.com/reel/fake-media-1/"


async def test_publish_refuses_unfinished() -> None:
    ig = FakeInstagram()
    c = await ig.create_reel_container("u1", "tok", "u", "c")
    with pytest.raises(IntegrationError):
        await ig.publish("u1", "tok", c)
    assert ig.published == []


async def test_container_error() -> None:
    ig = FakeInstagram()
    ig.container_error = True
    c = await ig.create_reel_container("u1", "tok", "u", "c")
    assert await ig.container_status("tok", c) == ContainerStatus.ERROR
    with pytest.raises(IntegrationError):
        await ig.publish("u1", "tok", c)


async def test_fail_next_publish_only_once() -> None:
    ig = FakeInstagram()
    c = await ig.create_reel_container("u1", "tok", "u", "c")
    await ig.container_status("tok", c)
    await ig.container_status("tok", c)
    ig.fail_next_publish = True
    with pytest.raises(IntegrationError):
        await ig.publish("u1", "tok", c)
    assert await ig.publish("u1", "tok", c) == "fake-media-1"


async def test_misc() -> None:
    ig = FakeInstagram()
    ig.usage = 4
    assert await ig.publishing_usage("u", "t") == 4
    assert await ig.account_username("42", "t") == "fake_42"
    token = await ig.refresh_token("abc")
    assert (token.access_token, token.expires_in_sec) == ("refreshed-abc", 5_184_000)
    one, two = await ig.media_insights("t", "m1"), await ig.media_insights("t", "m1")
    assert one == two and one.views >= one.reach and one.raw["views"] == one.views
