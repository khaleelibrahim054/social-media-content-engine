from typing import Any

import httpx

from reels.constants.instagram_api import (
    INSIGHT_METRICS,
    MEDIA_TYPE_REELS,
    RATE_LIMIT_ERROR_CODES,
    RATE_LIMIT_USAGE_FIELDS,
    TOKEN_ERROR_CODES,
    TOKEN_REFRESH_GRANT,
)
from reels.constants.limits import ERROR_TEXT_MAX_LENGTH
from reels.integrations.errors import InstagramRateLimitError, InstagramTokenError, IntegrationError
from reels.integrations.instagram.models import ContainerStatus, MediaInsights, RefreshedToken

HTTP_RATE_LIMITED = 429


class LiveInstagram:
    """Graph API client (spec §8). The access token travels in the request body/params only and never appears
    in an error message, so a failure can be logged and shown safely."""

    def __init__(
        self,
        graph_base_url: str,
        token_base_url: str,
        graph_version: str,
        timeout_sec: int,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._graph = f"{graph_base_url.rstrip('/')}/{graph_version}"
        self._token_base = token_base_url.rstrip("/")
        self._timeout = timeout_sec
        self._transport = transport

    async def create_reel_container(
        self, ig_user_id: str, access_token: str, video_url: str, caption: str
    ) -> str:
        data = await self._post(
            f"{self._graph}/{ig_user_id}/media",
            {
                "media_type": MEDIA_TYPE_REELS,
                "video_url": video_url,
                "caption": caption,
                "share_to_feed": "true",
                "access_token": access_token,
            },
        )
        return self._id(data, "container")

    async def container_status(self, access_token: str, container_id: str) -> ContainerStatus:
        data = await self._get(
            f"{self._graph}/{container_id}", {"fields": "status_code", "access_token": access_token}
        )
        try:
            return ContainerStatus(str(data["status_code"]))
        except (KeyError, ValueError) as error:
            raise IntegrationError(
                f"Instagram sent an unknown container status: {data.get('status_code')!r}"
            ) from error

    async def publish(self, ig_user_id: str, access_token: str, container_id: str) -> str:
        data = await self._post(
            f"{self._graph}/{ig_user_id}/media_publish",
            {"creation_id": container_id, "access_token": access_token},
        )
        return self._id(data, "media")

    async def permalink(self, access_token: str, media_id: str) -> str:
        data = await self._get(
            f"{self._graph}/{media_id}", {"fields": "permalink", "access_token": access_token}
        )
        link = data.get("permalink")
        if not isinstance(link, str) or not link:
            raise IntegrationError("Instagram returned no permalink")
        return link

    async def media_insights(self, access_token: str, media_id: str) -> MediaInsights:
        data = await self._get(
            f"{self._graph}/{media_id}/insights",
            {"metric": ",".join(INSIGHT_METRICS), "access_token": access_token},
        )
        values: dict[str, Any] = {}
        for entry in data.get("data", []):
            value = _metric_value(entry)
            if value is not None:
                values[str(entry.get("name"))] = value
        skip = values.get("reels_skip_rate")
        return MediaInsights(
            views=int(values.get("views", 0)),
            reach=int(values.get("reach", 0)),
            likes=int(values.get("likes", 0)),
            comments=int(values.get("comments", 0)),
            shares=int(values.get("shares", 0)),
            saved=int(values.get("saved", 0)),
            reels_skip_rate=float(skip) if skip is not None else None,
            raw=values,
        )

    async def refresh_token(self, access_token: str) -> RefreshedToken:
        data = await self._get(
            f"{self._token_base}/refresh_access_token",
            {"grant_type": TOKEN_REFRESH_GRANT, "access_token": access_token},
        )
        token, expires = data.get("access_token"), data.get("expires_in")
        if not isinstance(token, str) or not token or not isinstance(expires, int):
            raise IntegrationError("Instagram returned no refreshed token")
        return RefreshedToken(token, expires)

    async def publishing_usage(self, ig_user_id: str, access_token: str) -> int:
        data = await self._get(
            f"{self._graph}/{ig_user_id}/content_publishing_limit",
            {"fields": RATE_LIMIT_USAGE_FIELDS, "access_token": access_token},
        )
        rows = data.get("data") or [{}]
        return int(rows[0].get("quota_usage", 0))

    async def account_username(self, ig_user_id: str, access_token: str) -> str:
        data = await self._get(
            f"{self._graph}/{ig_user_id}", {"fields": "username", "access_token": access_token}
        )
        name = data.get("username")
        if not isinstance(name, str) or not name:
            raise IntegrationError("Instagram returned no username")
        return name

    async def _get(self, url: str, params: dict[str, str]) -> dict[str, Any]:
        return await self._send("GET", url, params=params)

    async def _post(self, url: str, form: dict[str, str]) -> dict[str, Any]:
        return await self._send("POST", url, data=form)

    async def _send(self, method: str, url: str, **kwargs: Any) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=self._timeout, transport=self._transport) as client:
                response = await client.request(method, url, **kwargs)
        except httpx.HTTPError as error:  # the message of a transport error can hold the URL (and token)
            raise IntegrationError(f"Instagram is not reachable ({type(error).__name__})") from None
        try:
            body = response.json()
        except ValueError:
            body = None
        payload: dict[str, Any] = body if isinstance(body, dict) else {}
        if response.is_success and "error" not in payload:
            return payload
        raise _error_for(response.status_code, payload)

    @staticmethod
    def _id(data: dict[str, Any], what: str) -> str:
        value = data.get("id")
        if not isinstance(value, str) or not value:
            raise IntegrationError(f"Instagram returned no {what} id")
        return value


def _metric_value(entry: dict[str, Any]) -> float | None:
    """A metric is reported either as `total_value` or as a `values` list; the first number wins."""
    candidates = [entry.get("total_value"), *(entry.get("values") or [])]
    for item in candidates:
        if isinstance(item, dict) and isinstance(item.get("value"), (int, float)):
            return float(item["value"])
    return None


def _error_for(status: int, payload: dict[str, Any]) -> IntegrationError:
    detail = payload.get("error")
    info: dict[str, Any] = detail if isinstance(detail, dict) else {}
    code = info.get("code")
    message = str(info.get("message") or f"HTTP {status}")[:ERROR_TEXT_MAX_LENGTH]
    text = f"Instagram error {code if code is not None else status}: {message}"
    if code in TOKEN_ERROR_CODES:
        return InstagramTokenError(text)
    if code in RATE_LIMIT_ERROR_CODES or status == HTTP_RATE_LIMITED:
        return InstagramRateLimitError(text)
    return IntegrationError(text)
