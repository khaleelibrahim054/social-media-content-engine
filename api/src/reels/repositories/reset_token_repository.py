import uuid
from datetime import datetime

from sqlalchemy import select, update

from reels.db.models.password_reset_token import PasswordResetToken
from reels.dtos.auth import ResetTokenRecord
from reels.repositories.base_repository import BaseRepository


class ResetTokenRepository(BaseRepository):
    async def add(self, user_id: uuid.UUID, token_hash: str, expires_at: datetime) -> None:
        now = self._clock.now()
        self._session.add(
            PasswordResetToken(
                user_id=user_id, token_hash=token_hash, expires_at=expires_at, created_at=now, updated_at=now
            )
        )
        await self._session.flush()

    async def get_by_hash(self, token_hash: str) -> ResetTokenRecord | None:
        row = await self._session.scalar(
            select(PasswordResetToken).where(
                PasswordResetToken.token_hash == token_hash, PasswordResetToken.deleted_at.is_(None)
            )
        )
        if row is None:
            return None
        return ResetTokenRecord(
            id=row.id, user_id=row.user_id, expires_at=row.expires_at, used_at=row.used_at
        )

    async def invalidate_all_for_user(self, user_id: uuid.UUID) -> None:
        """Marks every unused token of the user as used (a password change retires older links)."""
        now = self._clock.now()
        await self._session.execute(
            update(PasswordResetToken)
            .where(PasswordResetToken.user_id == user_id, PasswordResetToken.used_at.is_(None))
            .values(used_at=now, updated_at=now)
        )

    async def mark_used(self, token_id: uuid.UUID) -> bool:
        """Atomically consumes the token; False when it was already used (single use, even under a race)."""
        now = self._clock.now()
        result = await self._session.execute(
            update(PasswordResetToken)
            .where(PasswordResetToken.id == token_id, PasswordResetToken.used_at.is_(None))
            .values(used_at=now, updated_at=now)
        )
        return bool(result.rowcount)  # type: ignore[attr-defined]
