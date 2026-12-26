from urllib.parse import parse_qs

import httpx
import pytest
import respx

from reels.integrations.errors import InstagramRateLimitError, InstagramTokenError, IntegrationError
from reels.integrations.instagram.live import LiveInstagram
from reels.integrations.instagram.models import ContainerStatus

GRAPH = "https://graph.test"
TOKEN_HOST = "https://token.test"
SECRET = "SECRET-TOKEN-123"
BASE = f"{GRAPH}/v9.0"


def client() -> LiveInstagram:
    return LiveInstagram(GRAPH, TOKEN_HOST, "v9.0", 5)


def form(route: respx.Route) -> dict[str, str]:
    return {k: v[0] for k, v in parse_qs(route.calls.last.request.content.decode()).items()}


def query(route: respx.Route) -> dict[str, str]:
    return dict(route.calls.last.request.url.params)


def graph_error(code: int, message: str = "nope", status: int = 400) -> httpx.Response:
    return httpx.Response(
        status, json={"error": {"message": message, "code": code, "type": "OAuthException"}}
    )


@respx.mock
async def test_create_container_sends_the_spec_payload() -> None:
    route = respx.post(f"{BASE}/ig-1/media").mock(return_value=httpx.Response(200, json={"id": "c-1"}))
    assert await client().create_reel_container("ig-1", SECRET, "https://m/v.mp4", "cap #x") == "c-1"
    assert form(route) == {
        "media_type": "REELS",
        "video_url": "https://m/v.mp4",
        "caption": "cap #x",
        "share_to_feed": "true",
        "access_token": SECRET,
    }


@respx.mock
@pytest.mark.parametrize("code", ["IN_PROGRESS", "FINISHED", "ERROR", "EXPIRED"])
async def test_container_status_maps_every_code(code: str) -> None:
    route = respx.get(f"{BASE}/c-1").mock(return_value=httpx.Response(200, json={"status_code": code}))
    assert await client().container_status(SECRET, "c-1") == ContainerStatus(code)
    assert query(route)["fields"] == "status_code"


@respx.mock
async def test_unknown_container_status_is_an_error() -> None:
    respx.get(f"{BASE}/c-1").mock(return_value=httpx.Response(200, json={"status_code": "WAT"}))
    with pytest.raises(IntegrationError):
        await client().container_status(SECRET, "c-1")


@respx.mock
async def test_publish_and_permalink() -> None:
    route = respx.post(f"{BASE}/ig-1/media_publish").mock(
        return_value=httpx.Response(200, json={"id": "m-1"})
    )
    assert await client().publish("ig-1", SECRET, "c-1") == "m-1"
    assert form(route)["creation_id"] == "c-1"
    link = respx.get(f"{BASE}/m-1").mock(
        return_value=httpx.Response(200, json={"permalink": "https://www.instagram.com/reel/abc/"})
    )
    assert await client().permalink(SECRET, "m-1") == "https://www.instagram.com/reel/abc/"
    assert query(link)["fields"] == "permalink"


@respx.mock
async def test_missing_ids_are_errors() -> None:
    respx.post(f"{BASE}/ig-1/media").mock(return_value=httpx.Response(200, json={}))
    with pytest.raises(IntegrationError):
        await client().create_reel_container("ig-1", SECRET, "u", "c")
    respx.get(f"{BASE}/m-1").mock(return_value=httpx.Response(200, json={}))
    with pytest.raises(IntegrationError):
        await client().permalink(SECRET, "m-1")


@respx.mock
async def test_insights_values_and_total_value_shapes() -> None:
    body = {
        "data": [
            {"name": "views", "values": [{"value": 900}]},
            {"name": "reach", "total_value": {"value": 700}},
            {"name": "likes", "values": [{"value": 50}]},
            {"name": "comments", "values": [{"value": 4}]},
            {"name": "shares", "values": [{"value": 3}]},
            {"name": "saved", "values": [{"value": 8}]},
            {"name": "reels_skip_rate", "values": [{"value": 0.41}]},
        ]
    }
    route = respx.get(f"{BASE}/m-1/insights").mock(return_value=httpx.Response(200, json=body))
    got = await client().media_insights(SECRET, "m-1")
    assert (got.views, got.reach, got.likes, got.comments, got.shares, got.saved) == (900, 700, 50, 4, 3, 8)
    assert got.reels_skip_rate == 0.41
    assert query(route)["metric"] == "views,reach,likes,comments,shares,saved,reels_skip_rate"


@respx.mock
async def test_insights_missing_metrics_default_to_zero_and_no_skip_rate() -> None:
    respx.get(f"{BASE}/m-1/insights").mock(
        return_value=httpx.Response(200, json={"data": [{"name": "views", "values": [{"value": 5}]}]})
    )
    got = await client().media_insights(SECRET, "m-1")
    assert got.views == 5 and got.reach == 0 and got.reels_skip_rate is None


@respx.mock
async def test_refresh_token_uses_the_token_host() -> None:
    route = respx.get(f"{TOKEN_HOST}/refresh_access_token").mock(
        return_value=httpx.Response(200, json={"access_token": "new", "expires_in": 5184000})
    )
    got = await client().refresh_token(SECRET)
    assert (got.access_token, got.expires_in_sec) == ("new", 5184000)
    assert query(route)["grant_type"] == "ig_refresh_token"


@respx.mock
async def test_publishing_usage_and_username() -> None:
    usage = respx.get(f"{BASE}/ig-1/content_publishing_limit").mock(
        return_value=httpx.Response(200, json={"data": [{"quota_usage": 7, "config": {"quota_total": 100}}]})
    )
    assert await client().publishing_usage("ig-1", SECRET) == 7
    assert query(usage)["fields"] == "quota_usage,config"
    respx.get(f"{BASE}/ig-1").mock(return_value=httpx.Response(200, json={"username": "bakes"}))
    assert await client().account_username("ig-1", SECRET) == "bakes"


@respx.mock
async def test_publishing_usage_with_no_rows_is_zero() -> None:
    respx.get(f"{BASE}/ig-1/content_publishing_limit").mock(
        return_value=httpx.Response(200, json={"data": []})
    )
    assert await client().publishing_usage("ig-1", SECRET) == 0


@respx.mock
@pytest.mark.parametrize("code", [190, 102])
async def test_expired_token_is_a_token_error(code: int) -> None:
    respx.post(f"{BASE}/ig-1/media").mock(
        return_value=graph_error(code, "Error validating access token", 401)
    )
    with pytest.raises(InstagramTokenError):
        await client().create_reel_container("ig-1", SECRET, "u", "c")


@respx.mock
@pytest.mark.parametrize("code", [4, 17, 32, 613])
async def test_rate_limit_codes_are_retryable_errors(code: int) -> None:
    respx.get(f"{BASE}/ig-1/content_publishing_limit").mock(return_value=graph_error(code, "slow down"))
    with pytest.raises(InstagramRateLimitError):
        await client().publishing_usage("ig-1", SECRET)


@respx.mock
async def test_http_429_is_a_rate_limit() -> None:
    respx.get(f"{BASE}/m-1").mock(return_value=httpx.Response(429, text="too many"))
    with pytest.raises(InstagramRateLimitError):
        await client().permalink(SECRET, "m-1")


@respx.mock
async def test_other_graph_errors_carry_the_message() -> None:
    respx.post(f"{BASE}/ig-1/media_publish").mock(return_value=graph_error(9007, "Media ID is not available"))
    with pytest.raises(IntegrationError, match="9007: Media ID is not available") as raised:
        await client().publish("ig-1", SECRET, "c-1")
    assert not isinstance(raised.value, (InstagramTokenError, InstagramRateLimitError))


@respx.mock
async def test_server_error_without_json_body() -> None:
    respx.get(f"{BASE}/m-1").mock(return_value=httpx.Response(502, text="<html>bad gateway</html>"))
    with pytest.raises(IntegrationError, match="502"):
        await client().permalink(SECRET, "m-1")


@respx.mock
async def test_an_error_object_in_a_200_is_still_an_error() -> None:
    respx.get(f"{BASE}/m-1").mock(return_value=graph_error(190, "x", 200))
    with pytest.raises(InstagramTokenError):
        await client().permalink(SECRET, "m-1")


@respx.mock
async def test_transport_failure_never_leaks_the_token() -> None:
    respx.get(f"{BASE}/m-1").mock(
        side_effect=httpx.ConnectError(f"cannot connect {BASE}/m-1?access_token={SECRET}")
    )
    with pytest.raises(IntegrationError) as raised:
        await client().permalink(SECRET, "m-1")
    assert SECRET not in str(raised.value) and SECRET not in repr(raised.value.__cause__)


@respx.mock
async def test_graph_error_text_is_bounded() -> None:
    respx.get(f"{BASE}/m-1").mock(return_value=graph_error(1, "x" * 5000))
    with pytest.raises(IntegrationError) as raised:
        await client().permalink(SECRET, "m-1")
    assert len(str(raised.value)) < 700


@respx.mock
async def test_published_container_status_is_understood() -> None:
    respx.get(f"{BASE}/c-1").mock(return_value=httpx.Response(200, json={"status_code": "PUBLISHED"}))
    assert await client().container_status(SECRET, "c-1") == ContainerStatus.PUBLISHED
