from datetime import timedelta
import asyncio
from pathlib import Path

from reels.clock_protocol import Clock
from reels.constants.routes import API_PREFIX, MEDIA_PATH
from reels.domain.media_token import sign_media_key
from reels.integrations.errors import IntegrationError, StorageNotFoundError


class LiveStorage:
    """Local-disk storage under `STORAGE_DIR`; files are served by the API at `MEDIA_PATH` behind a signed,
    expiring token."""

    def __init__(self, root: str, public_base_url: str, secret: str, clock: Clock) -> None:
        self._root = Path(root).resolve()
        self._base = public_base_url.rstrip("/")
        self._secret = secret
        self._clock = clock

    def _path(self, key: str) -> Path:
        path = (self._root / key).resolve()
        if not key or key.startswith("/") or not path.is_relative_to(self._root):
            raise IntegrationError(f"invalid storage key: {key!r}")
        return path

    async def put(self, key: str, data: bytes, content_type: str) -> None:
        path = self._path(key)

        def write() -> None:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(path.name + ".part")
            tmp.write_bytes(data)
            tmp.replace(path)  # a reader never sees half a file

        await asyncio.to_thread(write)

    async def get(self, key: str) -> bytes:
        path = self._path(key)
        try:
            return await asyncio.to_thread(path.read_bytes)
        except FileNotFoundError as error:
            raise StorageNotFoundError(key) from error

    async def exists(self, key: str) -> bool:
        return await asyncio.to_thread(self._path(key).is_file)

    async def signed_url(self, key: str, ttl_sec: int) -> str:
        self._path(key)
        token = sign_media_key(key, self._clock.now() + timedelta(seconds=ttl_sec), self._secret)
        return f"{self._base}{API_PREFIX}{MEDIA_PATH.format(token=token)}"

    async def delete(self, key: str) -> None:
        await asyncio.to_thread(self._path(key).unlink, True)
