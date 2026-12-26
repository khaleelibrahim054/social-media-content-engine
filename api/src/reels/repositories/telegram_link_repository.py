import uuid
from datetime import datetime

from sqlalchemy import select, update

from reels.db.models.telegram_link_code import TelegramLinkCode
from reels.dtos.base import CamelModel
from reels.repositories.base_repository import BaseRepository


class LinkCodeRecord(CamelModel):
    id: uuid.UUID
    user_id: uuid.UUID
    expires_at: datetime
    used_at: datetime | None


class TelegramLinkRepository(BaseRepository):
    async def add(self, user_id: uuid.UUID, code_hash: str, expires_at: datetime) -> None:
        now = self._clock.now()
        self._session.add(
            TelegramLinkCode(
                user_id=user_id, code_hash=code_hash, expires_at=expires_at, created_at=now, updated_at=now
            )
        )
        await self._session.flush()

    async def get_by_hash(self, code_hash: str) -> LinkCodeRecord | None:
        row = await self._session.scalar(
            select(TelegramLinkCode).where(
                TelegramLinkCode.code_hash == code_hash, TelegramLinkCode.deleted_at.is_(None)
            )
        )
        if row is None:
            return None
        return LinkCodeRecord(id=row.id, user_id=row.user_id, expires_at=row.expires_at, used_at=row.used_at)

    async def invalidate_all_for_user(self, user_id: uuid.UUID) -> None:
        """A new code retires the user's older unused ones."""
        now = self._clock.now()
        await self._session.execute(
            update(TelegramLinkCode)
            .where(TelegramLinkCode.user_id == user_id, TelegramLinkCode.used_at.is_(None))
            .values(used_at=now, updated_at=now)
        )

    async def mark_used(self, code_id: uuid.UUID) -> bool:
        """Atomically consumes the code; False when it was already used."""
        now = self._clock.now()
        result = await self._session.execute(
            update(TelegramLinkCode)
            .where(TelegramLinkCode.id == code_id, TelegramLinkCode.used_at.is_(None))
            .returning(TelegramLinkCode.id)
            .values(used_at=now, updated_at=now)
        )
        return result.scalar_one_or_none() is not None
