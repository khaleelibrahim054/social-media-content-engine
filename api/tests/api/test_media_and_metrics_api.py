from datetime import timedelta

import httpx

from reels.constants.routes import API_PREFIX
from reels.container import Container
from reels.domain.media_token import sign_media_key
from reels.enums.reel_status import ReelStatus as S
from reels.enums.role_key import RoleKey
from reels.integrations.storage.fake import FakeStorage
from tests.api.test_phase2_api import _login
from tests.services.test_metrics_service import published, snapshot
from tests.support.factories import PASSWORD, make_user
from tests.support.fixed_clock import FixedClock
from tests.support.reels import make_page

SECRET = "test-signing-secret"


async def put_video(
    container: Container, clock: FixedClock, ttl: int = 3600, key: str = "reels/v1.mp4"
) -> str:
    assert isinstance(container.storage, FakeStorage)
    await container.storage.put(key, b"0123456789", "video/mp4")
    return sign_media_key(key, clock.now() + timedelta(seconds=ttl), SECRET)


async def test_media_link_serves_the_file_without_a_session(
    client: httpx.AsyncClient, container: Container, clock: FixedClock
) -> None:
    token = await put_video(container, clock)
    r = await client.get(f"{API_PREFIX}/media/{token}")
    assert r.status_code == 200 and r.content == b"0123456789"
    assert r.headers["content-type"] == "video/mp4" and r.headers["accept-ranges"] == "bytes"


async def test_media_link_supports_range_requests(
    client: httpx.AsyncClient, container: Container, clock: FixedClock
) -> None:
    token = await put_video(container, clock)
    r = await client.get(f"{API_PREFIX}/media/{token}", headers={"Range": "bytes=2-5"})
    assert r.status_code == 206 and r.content == b"2345" and r.headers["content-range"] == "bytes 2-5/10"
    r = await client.get(f"{API_PREFIX}/media/{token}", headers={"Range": "bytes=-3"})
    assert r.status_code == 206 and r.content == b"789"
    r = await client.get(f"{API_PREFIX}/media/{token}", headers={"Range": "bytes=50-"})
    assert r.status_code == 416 and r.headers["content-range"] == "bytes */10"


async def test_expired_tampered_and_missing_links_are_all_the_same_404(
    client: httpx.AsyncClient, container: Container, clock: FixedClock
) -> None:
    token = await put_video(container, clock, ttl=60)
    clock.advance(seconds=61)
    expired = await client.get(f"{API_PREFIX}/media/{token}")
    forged = await client.get(
        f"{API_PREFIX}/media/{sign_media_key('reels/v1.mp4', clock.now() + timedelta(hours=1), 'x')}"
    )
    absent = await client.get(
        f"{API_PREFIX}/media/{sign_media_key('nothing.mp4', clock.now() + timedelta(hours=1), SECRET)}"
    )
    garbage = await client.get(f"{API_PREFIX}/media/not-a-token")
    for r in (expired, forged, absent, garbage):
        assert r.status_code == 404 and r.json()["errorKey"] == "media.not_found"


async def test_metrics_endpoints_need_the_permission_and_return_derived_numbers(
    client: httpx.AsyncClient, container: Container, clock: FixedClock
) -> None:
    assert (await client.get(f"{API_PREFIX}/metrics/overview")).status_code == 401
    page = await make_page(container)
    reel = await published(container, page, clock, 1, "m-1")
    await snapshot(container, reel, clock.now(), 500, 400, likes=40, skip=0.3)
    await _login(client, container)
    o = await client.get(f"{API_PREFIX}/metrics/overview", params={"page": str(page.id)})
    assert o.status_code == 200, o.text
    body = o.json()
    assert body["views"] == 500 and body["engagementRate"] == 0.115 and body["skipRate"] == 0.3
    assert body["top"][0]["title"].startswith("[Claude QA]") and body["bestTime"]["hour"] >= 0
    reels = await client.get(f"{API_PREFIX}/metrics/reels", params={"page": str(page.id), "limit": 10})
    assert reels.json()["total"] == 1 and reels.json()["items"][0]["series"][0]["views"] == 500
    bad = await client.get(
        f"{API_PREFIX}/metrics/overview",
        params={"from": "2026-02-01T00:00:00Z", "to": "2026-01-01T00:00:00Z"},
    )
    assert bad.status_code == 400 and bad.json()["errorKey"] == "metrics.invalid_range"


async def test_a_user_without_metrics_view_is_refused(
    client: httpx.AsyncClient, container: Container
) -> None:
    await make_user(container, "nobody@example.test", role=None)
    login = await client.post(
        f"{API_PREFIX}/auth/login", json={"email": "nobody@example.test", "password": PASSWORD}
    )
    assert login.status_code == 200
    assert (await client.get(f"{API_PREFIX}/metrics/overview")).status_code == 403
    assert (await client.get(f"{API_PREFIX}/metrics/reels")).status_code == 403


async def test_a_reviewer_can_view_metrics(client: httpx.AsyncClient, container: Container) -> None:
    await make_user(container, "rev@example.test", role=RoleKey.REVIEWER)
    await client.post(f"{API_PREFIX}/auth/login", json={"email": "rev@example.test", "password": PASSWORD})
    assert (await client.get(f"{API_PREFIX}/metrics/overview")).status_code == 200


def test_reel_status_published_is_what_metrics_count() -> None:
    assert S.PUBLISHED.value == "PUBLISHED"
