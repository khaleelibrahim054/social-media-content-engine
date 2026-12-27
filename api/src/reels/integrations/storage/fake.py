import hashlib

from reels.integrations.errors import IntegrationError, StorageNotFoundError


class FakeStorage:
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}
        self.content_types: dict[str, str] = {}

    @staticmethod
    def _check(key: str) -> None:
        if not key or key.startswith("/") or ".." in key:
            raise IntegrationError(f"invalid storage key: {key!r}")

    async def put(self, key: str, data: bytes, content_type: str) -> None:
        self._check(key)
        self.objects[key] = data
        self.content_types[key] = content_type

    async def get(self, key: str) -> bytes:
        self._check(key)
        if key not in self.objects:
            raise StorageNotFoundError(key)
        return self.objects[key]

    async def exists(self, key: str) -> bool:
        self._check(key)
        return key in self.objects

    async def signed_url(self, key: str, ttl_sec: int) -> str:
        self._check(key)
        sig = hashlib.sha256(f"{key}:{ttl_sec}".encode()).hexdigest()[:16]
        return f"https://fake-storage.test/{key}?ttl={ttl_sec}&sig={sig}"

    async def delete(self, key: str) -> None:
        self._check(key)
        self.objects.pop(key, None)
        self.content_types.pop(key, None)
