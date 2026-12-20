from sqlalchemy.ext.asyncio import AsyncSession

from reels.clock_protocol import Clock


class BaseRepository:
    """Repositories are the only code that touches the SQLAlchemy session and models. They return DTOs."""

    def __init__(self, session: AsyncSession, clock: Clock) -> None:
        self._session = session
        self._clock = clock
