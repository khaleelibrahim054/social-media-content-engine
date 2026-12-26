import mimetypes

from reels.clock_protocol import Clock
from reels.constants.limits import MEDIA_CONTENT_TYPE_DEFAULT
from reels.domain.media_token import verify_media_token
from reels.dtos.media import MediaFile
from reels.integrations.errors import IntegrationError, StorageNotFoundError
from reels.integrations.storage.client import StorageClient
from reels.result import Err, Ok, Result


class MediaService:
    """Serves a stored file to whoever holds a valid signed link (local storage). Every failure — bad
    signature, expired, missing — is the same `media.not_found`, so nothing is revealed about what exists."""

    def __init__(self, clock: Clock, storage: StorageClient, secret: str) -> None:
        self._clock = clock
        self._storage = storage
        self._secret = secret

    async def fetch(self, token: str) -> Result[MediaFile]:
        key = verify_media_token(token, self._clock.now(), self._secret)
        if key is None:
            return Err("media.not_found")
        try:
            data = await self._storage.get(key)
        except (StorageNotFoundError, IntegrationError):
            return Err("media.not_found")
        content_type = mimetypes.guess_type(key)[0] or MEDIA_CONTENT_TYPE_DEFAULT
        return Ok(MediaFile(data, content_type))
