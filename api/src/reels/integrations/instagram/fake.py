import hashlib

from reels.integrations.errors import IntegrationError
from reels.integrations.instagram.models import ContainerStatus, MediaInsights, RefreshedToken


class FakeInstagram:
    def __init__(self) -> None:
        self.containers_created: list[tuple[str, str, str]] = []  # (ig_user_id, video_url, caption)
        self.published: list[tuple[str, str]] = []  # (ig_user_id, container_id)
        self.usage = 0
        self.container_error = False
        self.fail_next_publish = False
        self._container_seq = 0
        self._media_seq = 0
        self._polled: set[str] = set()
        self._containers: set[str] = set()

    async def create_reel_container(
        self, ig_user_id: str, access_token: str, video_url: str, caption: str
    ) -> str:
        self._container_seq += 1
        container_id = f"fake-container-{self._container_seq}"
        self._containers.add(container_id)
        self.containers_created.append((ig_user_id, video_url, caption))
        return container_id

    async def container_status(self, access_token: str, container_id: str) -> ContainerStatus:
        if container_id not in self._containers:
            raise IntegrationError(f"unknown container {container_id}")
        if self.container_error:
            return ContainerStatus.ERROR
        if container_id not in self._polled:
            self._polled.add(container_id)
            return ContainerStatus.IN_PROGRESS
        return ContainerStatus.FINISHED

    async def publish(self, ig_user_id: str, access_token: str, container_id: str) -> str:
        if self.fail_next_publish:
            self.fail_next_publish = False
            raise IntegrationError("publish failed")
        if container_id not in self._containers or container_id not in self._polled or self.container_error:
            raise IntegrationError(f"container {container_id} is not FINISHED")
        self._media_seq += 1
        self.published.append((ig_user_id, container_id))
        return f"fake-media-{self._media_seq}"

    async def permalink(self, access_token: str, media_id: str) -> str:
        return f"https://www.instagram.com/reel/{media_id}/"

    async def media_insights(self, access_token: str, media_id: str) -> MediaInsights:
        digest = hashlib.sha256(media_id.encode()).digest()
        views = 1000 + digest[0] * 10
        reach = views - digest[1]
        likes, comments, shares, saved = digest[2], digest[3] % 20, digest[4] % 30, digest[5] % 40
        skip = round(digest[6] / 255, 3)
        raw = {
            "views": views,
            "reach": reach,
            "likes": likes,
            "comments": comments,
            "shares": shares,
            "saved": saved,
            "reels_skip_rate": skip,
        }
        return MediaInsights(views, reach, likes, comments, shares, saved, skip, raw)

    async def refresh_token(self, access_token: str) -> RefreshedToken:
        return RefreshedToken("refreshed-" + access_token, 5_184_000)

    async def publishing_usage(self, ig_user_id: str, access_token: str) -> int:
        return self.usage

    async def account_username(self, ig_user_id: str, access_token: str) -> str:
        return "fake_" + ig_user_id
