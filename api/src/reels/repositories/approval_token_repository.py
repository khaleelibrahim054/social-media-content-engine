import uuid
from datetime import datetime

from sqlalchemy import select, update

from reels.db.models.approval_token import ApprovalToken
from reels.dtos.base import CamelModel
from reels.enums.approval_action import ApprovalAction
from reels.repositories.base_repository import BaseRepository


class ApprovalTokenRecord(CamelModel):
    token: str
    reel_id: uuid.UUID
    version: int
    action: ApprovalAction
    expires_at: datetime
    used_at: datetime | None


class ApprovalTokenRepository(BaseRepository):
    async def add(
        self, token: str, reel_id: uuid.UUID, version: int, action: ApprovalAction, expires_at: datetime
    ) -> None:
        now = self._clock.now()
        self._session.add(
            ApprovalToken(
                token=token,
                reel_id=reel_id,
                version=version,
                action=action,
                expires_at=expires_at,
                created_at=now,
                updated_at=now,
            )
        )
        await self._session.flush()

    async def get(self, token: str) -> ApprovalTokenRecord | None:
        row = await self._session.scalar(
            select(ApprovalToken).where(ApprovalToken.token == token, ApprovalToken.deleted_at.is_(None))
        )
        if row is None:
            return None
        return ApprovalTokenRecord(
            token=row.token,
            reel_id=row.reel_id,
            version=row.version,
            action=row.action,
            expires_at=row.expires_at,
            used_at=row.used_at,
        )

    async def mark_used(self, token: str) -> bool:
        """Single use: True only for the call that flips `used_at` from NULL."""
        result = await self._session.execute(
            update(ApprovalToken)
            .where(ApprovalToken.token == token, ApprovalToken.used_at.is_(None))
            .values(used_at=self._clock.now(), updated_at=self._clock.now())
            .returning(ApprovalToken.id)
        )
        return result.scalar_one_or_none() is not None

    async def release(self, token: str) -> None:
        """Gives a consumed token back (its action was refused, so the button must keep working)."""
        await self._session.execute(
            update(ApprovalToken)
            .where(ApprovalToken.token == token)
            .values(used_at=None, updated_at=self._clock.now())
        )

    async def invalidate_for_reel(self, reel_id: uuid.UUID) -> None:
        """Retires every unused token of the reel (it was approved, dropped or sent back for changes)."""
        now = self._clock.now()
        await self._session.execute(
            update(ApprovalToken)
            .where(ApprovalToken.reel_id == reel_id, ApprovalToken.used_at.is_(None))
            .values(used_at=now, updated_at=now)
        )
