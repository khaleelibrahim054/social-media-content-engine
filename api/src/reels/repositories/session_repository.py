import uuid
from datetime import datetime

from sqlalchemy import select, update

from reels.db.models.session import Session
from reels.dtos.auth import SessionRecord
from reels.repositories.base_repository import BaseRepository


def _record(row: Session) -> SessionRecord:
    return SessionRecord(
        id=row.id,
        user_id=row.user_id,
        csrf_token=row.csrf_token,
        expires_at=row.expires_at,
        last_seen_at=row.last_seen_at,
    )


class SessionRepository(BaseRepository):
    async def add(
        self,
        user_id: uuid.UUID,
        token_hash: str,
        csrf_token: str,
        expires_at: datetime,
        ip: str | None,
        user_agent: str | None,
    ) -> SessionRecord:
        now = self._clock.now()
        row = Session(
            user_id=user_id,
            token_hash=token_hash,
            csrf_token=csrf_token,
            expires_at=expires_at,
            last_seen_at=now,
            ip=ip,
            user_agent=user_agent,
            created_at=now,
            updated_at=now,
        )
        self._session.add(row)
        await self._session.flush()
        return _record(row)

    async def get_live(self, token_hash: str) -> SessionRecord | None:
        """The session behind a token hash, unless it was revoked or has expired."""
        row = await self._session.scalar(
            select(Session).where(
                Session.token_hash == token_hash,
                Session.deleted_at.is_(None),
                Session.expires_at > self._clock.now(),
            )
        )
        return _record(row) if row else None

    async def touch(self, session_id: uuid.UUID) -> None:
        now = self._clock.now()
        await self._session.execute(
            update(Session).where(Session.id == session_id).values(last_seen_at=now, updated_at=now)
        )

    async def revoke(self, session_id: uuid.UUID) -> None:
        now = self._clock.now()
        await self._session.execute(
            update(Session)
            .where(Session.id == session_id, Session.deleted_at.is_(None))
            .values(deleted_at=now, updated_at=now)
        )

    async def revoke_all_for_user(self, user_id: uuid.UUID) -> int:
        now = self._clock.now()
        result = await self._session.execute(
            update(Session)
            .where(Session.user_id == user_id, Session.deleted_at.is_(None))
            .values(deleted_at=now, updated_at=now)
        )
        return int(result.rowcount or 0)  # type: ignore[attr-defined]
