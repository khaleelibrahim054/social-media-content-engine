import uuid
from collections.abc import Awaitable, Callable

from reels.constants.limits import IG_PUBLISH_LIMIT_PER_DAY
from reels.domain.token_cipher import TokenCipher
from reels.dtos.generation import PublishInput
from reels.integrations.errors import InstagramTokenError, IntegrationError
from reels.integrations.instagram.client import InstagramClient
from reels.integrations.instagram.models import ContainerStatus
from reels.integrations.storage.client import StorageClient
from reels.messages import message_for
from reels.result import Err, Ok, Result
from reels.services.reel_lifecycle_service import ReelLifecycleService

Sleep = Callable[[float], Awaitable[None]]
GATE_REFUSED = "reels.publish.not_approved"


class PublishService:
    """Publishes the approved version of a reel to Instagram (spec §8). Idempotent: one reel version is never
    posted twice — a stored media id short-circuits, a stored container is reused, and the media id is saved
    before anything else can fail."""

    def __init__(
        self,
        lifecycle: ReelLifecycleService,
        instagram: InstagramClient,
        storage: StorageClient,
        cipher: TokenCipher,
        sleep: Sleep,
        poll_sec: int,
        poll_max_attempts: int,
        media_url_ttl_sec: int,
    ) -> None:
        self._lifecycle = lifecycle
        self._instagram = instagram
        self._storage = storage
        self._cipher = cipher
        self._sleep = sleep
        self._poll_sec = poll_sec
        self._poll_max = poll_max_attempts
        self._url_ttl = media_url_ttl_sec

    async def publish(self, reel_id: uuid.UUID) -> Result[None]:
        """`Err(reels.job.skipped)` means there was nothing to do. Any other `Err` is final and has already
        failed the reel; an integration error is raised so the job retries."""
        begun = await self._lifecycle.begin_publish(reel_id)
        if isinstance(begun, Err):
            return begun
        job = begun.value
        token = self._cipher.decrypt(job.ig_access_token_cipher) if job.ig_access_token_cipher else None
        if not job.ig_user_id or token is None:
            return await self._give_up(reel_id, "publish.not_connected")
        if job.ig_media_id is None:
            try:
                error = await self._post(job, job.ig_user_id, token)
            except InstagramTokenError:  # retrying cannot help: the owner must reconnect the page
                return await self._give_up(reel_id, "publish.token_expired")
            if error == GATE_REFUSED:  # already audited; the reel moved on, nothing to fail
                return Err(error)
            if error:
                return await self._give_up(reel_id, error)
        else:
            await self._ensure_permalink(job, token)
        completed = await self._lifecycle.complete_publish(reel_id)
        return Ok(None) if isinstance(completed, Ok) else completed

    async def _post(self, job: PublishInput, ig_user_id: str, token: str) -> str | None:
        if await self._instagram.publishing_usage(ig_user_id, token) >= IG_PUBLISH_LIMIT_PER_DAY:
            raise IntegrationError("Instagram publishing limit reached; trying again later")
        container = job.ig_container_id
        if container is None:
            if job.video_key is None:
                return "publish.no_video"
            url = await self._storage.signed_url(job.video_key, self._url_ttl)
            caption = "\n\n".join(part for part in (job.caption, " ".join(job.hashtags)) if part)
            container = await self._instagram.create_reel_container(ig_user_id, token, url, caption)
            await self._lifecycle.record_container(job.reel_id, container)
        status = await self._wait_finished(token, container)
        if status is ContainerStatus.PUBLISHED:
            # a previous attempt posted it but its media id was lost: never create or publish again
            return "publish.possibly_posted"
        if status is not ContainerStatus.FINISHED:
            await self._lifecycle.record_container(job.reel_id, None)
            return "publish.container_failed"
        if isinstance(await self._lifecycle.confirm_publish(job.reel_id), Err):
            return GATE_REFUSED
        media_id = await self._instagram.publish(ig_user_id, token, container)
        await self._lifecycle.record_media(job.reel_id, media_id, None)
        await self._ensure_permalink(
            job.model_copy(update={"ig_media_id": media_id, "permalink": None}), token
        )
        return None

    async def _wait_finished(self, token: str, container: str) -> ContainerStatus:
        for _ in range(self._poll_max):
            status = await self._instagram.container_status(token, container)
            if status is not ContainerStatus.IN_PROGRESS:
                return status
            await self._sleep(self._poll_sec)
        raise IntegrationError("Instagram is still processing the video; trying again later")

    async def _ensure_permalink(self, job: PublishInput, token: str) -> None:
        if job.permalink or job.ig_media_id is None:
            return
        try:
            link = await self._instagram.permalink(token, job.ig_media_id)
        except IntegrationError:
            return  # the reel is posted; the link is cosmetic and must never cause a second post
        await self._lifecycle.record_media(job.reel_id, job.ig_media_id, link)

    async def _give_up(self, reel_id: uuid.UUID, error_key: str) -> Result[None]:
        await self._lifecycle.fail_publish(reel_id, message_for(error_key))
        return Err(error_key)
