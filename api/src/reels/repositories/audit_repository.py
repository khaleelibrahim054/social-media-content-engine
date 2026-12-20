import uuid

from sqlalchemy import Select, func, select

from reels.db.models.audit_log import AuditLog
from reels.db.models.user import User
from reels.domain.redaction import redact
from reels.dtos.audit import AuditEntryDto, AuditFilter, NewAuditEntry
from reels.repositories.base_repository import BaseRepository


class AuditRepository(BaseRepository):
    """Append-only: this class deliberately has no update or delete (a test and a DB trigger enforce it)."""

    async def add(self, entry: NewAuditEntry) -> uuid.UUID:
        now = self._clock.now()
        row = AuditLog(
            created_at=now,
            updated_at=now,
            actor_user_id=entry.actor_user_id,
            actor_kind=entry.actor_kind,
            action=entry.action,
            entity_type=entry.entity_type,
            entity_id=entry.entity_id,
            data=redact(entry.data),
            reason=entry.reason,
        )
        self._session.add(row)
        await self._session.flush()
        return row.id

    @staticmethod
    def _filtered(
        statement: Select[tuple[AuditLog, str | None]], f: AuditFilter
    ) -> Select[tuple[AuditLog, str | None]]:
        if f.action:
            statement = statement.where(AuditLog.action == f.action)
        if f.actor_user_id:
            statement = statement.where(AuditLog.actor_user_id == f.actor_user_id)
        if f.entity_type:
            statement = statement.where(AuditLog.entity_type == f.entity_type)
        if f.entity_id:
            statement = statement.where(AuditLog.entity_id == f.entity_id)
        if f.date_from:
            statement = statement.where(AuditLog.created_at >= f.date_from)
        if f.date_to:
            statement = statement.where(AuditLog.created_at <= f.date_to)
        return statement

    async def count(self, f: AuditFilter) -> int:
        statement = self._filtered(
            select(AuditLog, User.name).outerjoin(User, User.id == AuditLog.actor_user_id), f
        )
        total = await self._session.scalar(select(func.count()).select_from(statement.subquery()))
        return int(total or 0)

    async def search(self, f: AuditFilter) -> list[AuditEntryDto]:
        statement = self._filtered(
            select(AuditLog, User.name).outerjoin(User, User.id == AuditLog.actor_user_id), f
        )
        statement = (
            statement.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(f.limit).offset(f.offset)
        )
        rows = (await self._session.execute(statement)).all()
        return [
            AuditEntryDto(
                id=log.id,
                created_at=log.created_at,
                actor_user_id=log.actor_user_id,
                actor_name=name,
                actor_kind=log.actor_kind,
                action=log.action,
                entity_type=log.entity_type,
                entity_id=log.entity_id,
                data=log.data,
                reason=log.reason,
            )
            for log, name in rows
        ]
