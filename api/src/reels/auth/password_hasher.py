import asyncio

from argon2 import PasswordHasher as Argon2
from argon2.exceptions import InvalidHashError, VerificationError


class PasswordHasher:
    """argon2id hashing off the event loop."""

    def __init__(self, time_cost: int = 3, memory_kib: int = 65536, parallelism: int = 4) -> None:
        self._argon2 = Argon2(time_cost=time_cost, memory_cost=memory_kib, parallelism=parallelism)
        self._dummy_hash = self._argon2.hash("not-a-real-password")

    async def hash(self, password: str) -> str:
        return await asyncio.to_thread(self._argon2.hash, password)

    async def verify(self, password_hash: str | None, password: str) -> bool:
        """Always does the work of a verification (even for an unknown user) so timing doesn't leak."""
        return await asyncio.to_thread(
            self._verify, password_hash or self._dummy_hash, password, password_hash is None
        )

    def _verify(self, password_hash: str, password: str, force_fail: bool) -> bool:
        try:
            ok = self._argon2.verify(password_hash, password)
        except (VerificationError, InvalidHashError):
            return False
        return ok and not force_fail
