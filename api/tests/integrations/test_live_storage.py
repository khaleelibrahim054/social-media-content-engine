import re
from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import boto3
import pytest
from botocore.stub import Stubber

from reels.constants.routes import API_PREFIX
from reels.domain.media_token import verify_media_token
from reels.integrations.errors import IntegrationError, StorageNotFoundError
from reels.integrations.storage.live import LiveStorage
from reels.integrations.storage.s3 import S3Storage
from tests.support.fixed_clock import FixedClock

SECRET = "test-signing-secret"


def store(tmp_path, clock: FixedClock) -> LiveStorage:  # type: ignore[no-untyped-def]
    return LiveStorage(str(tmp_path), "https://reels.example.test/", SECRET, clock)


async def test_local_roundtrip_exists_delete(tmp_path, clock: FixedClock) -> None:  # type: ignore[no-untyped-def]
    s = store(tmp_path, clock)
    assert not await s.exists("a/b.mp4")
    await s.put("a/b.mp4", b"data", "video/mp4")
    assert await s.exists("a/b.mp4") and await s.get("a/b.mp4") == b"data"
    assert not list(tmp_path.rglob("*.part"))
    await s.delete("a/b.mp4")
    await s.delete("a/b.mp4")  # deleting twice is fine
    with pytest.raises(StorageNotFoundError):
        await s.get("a/b.mp4")


@pytest.mark.parametrize("key", ["", "/etc/passwd", "../x", "a/../../x"])
async def test_local_refuses_keys_outside_the_root(tmp_path, clock: FixedClock, key: str) -> None:  # type: ignore[no-untyped-def]
    s = store(tmp_path, clock)
    with pytest.raises(IntegrationError):
        await s.put(key, b"x", "text/plain")
    with pytest.raises(IntegrationError):
        await s.signed_url(key, 60)


async def test_signed_url_is_public_https_and_expires(tmp_path, clock: FixedClock) -> None:  # type: ignore[no-untyped-def]
    s = store(tmp_path, clock)
    url = await s.signed_url("reels/v1.mp4", 7200)
    assert url.startswith(f"https://reels.example.test{API_PREFIX}/media/")
    token = url.rsplit("/", 1)[1]
    assert verify_media_token(token, clock.now(), SECRET) == "reels/v1.mp4"
    assert verify_media_token(token, clock.now() + timedelta(seconds=7199), SECRET) == "reels/v1.mp4"
    assert verify_media_token(token, clock.now() + timedelta(seconds=7200), SECRET) is None


def s3_client():  # type: ignore[no-untyped-def]
    return boto3.client(
        "s3", region_name="eu-west-1", aws_access_key_id="AKIATEST", aws_secret_access_key="secret"
    )


def test_s3_presigned_url_names_bucket_key_and_ttl() -> None:
    import asyncio

    s = S3Storage("bkt", "eu-west-1", "", "AKIATEST", "secret")
    url = asyncio.run(s.signed_url("reels/v1.mp4", 7200))
    parsed = urlparse(url)
    assert "bkt" in url and parsed.path.endswith("reels/v1.mp4")
    assert parse_qs(parsed.query)["X-Amz-Expires"] == ["7200"]
    assert re.search(r"X-Amz-Signature=", url)


async def test_s3_put_get_exists_delete_with_a_stubbed_client() -> None:
    from io import BytesIO

    from botocore.response import StreamingBody

    client = s3_client()
    s = S3Storage("bkt", "", "", "", "", client=client)
    with Stubber(client) as stub:
        stub.add_response(
            "put_object",
            {},
            {"Bucket": "bkt", "Key": "k.mp4", "Body": b"abc", "ContentType": "video/mp4"},
        )
        stub.add_response(
            "get_object", {"Body": StreamingBody(BytesIO(b"abc"), 3)}, {"Bucket": "bkt", "Key": "k.mp4"}
        )
        stub.add_response("head_object", {}, {"Bucket": "bkt", "Key": "k.mp4"})
        stub.add_client_error("head_object", "404", expected_params={"Bucket": "bkt", "Key": "gone"})
        stub.add_client_error("get_object", "NoSuchKey", expected_params={"Bucket": "bkt", "Key": "gone"})
        stub.add_client_error("get_object", "AccessDenied", expected_params={"Bucket": "bkt", "Key": "k"})
        stub.add_response("delete_object", {}, {"Bucket": "bkt", "Key": "k.mp4"})
        await s.put("k.mp4", b"abc", "video/mp4")
        assert await s.get("k.mp4") == b"abc"
        assert await s.exists("k.mp4") and not await s.exists("gone")
        with pytest.raises(StorageNotFoundError):
            await s.get("gone")
        with pytest.raises(IntegrationError, match="AccessDenied"):
            await s.get("k")
        await s.delete("k.mp4")


async def test_s3_refuses_bad_keys() -> None:
    s = S3Storage("bkt", "", "", "", "", client=s3_client())
    with pytest.raises(IntegrationError):
        await s.put("../x", b"", "text/plain")
