import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


class HealthRepository:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession], timeout_sec: float) -> None:
        self._session_factory = session_factory
        self._timeout_sec = timeout_sec

    async def database_ok(self) -> bool:
        try:
            async with asyncio.timeout(self._timeout_sec), self._session_factory() as session:
                await session.execute(text("SELECT 1"))
        except Exception:
            return False
        return True
