import uuid

from sqlalchemy import select, update

from reels.db.models.telegram_message import TelegramMessage
from reels.dtos.base import CamelModel
from reels.enums.telegram_message_kind import TelegramMessageKind
from reels.repositories.base_repository import BaseRepository


class TelegramMessageRecord(CamelModel):
    id: uuid.UUID
    reel_id: uuid.UUID
    version: int
    chat_id: int
    message_id: int
    kind: TelegramMessageKind
    has_buttons: bool


def _record(row: TelegramMessage) -> TelegramMessageRecord:
    return TelegramMessageRecord(
        id=row.id,
        reel_id=row.reel_id,
        version=row.version,
        chat_id=row.chat_id,
        message_id=row.message_id,
        kind=row.kind,
        has_buttons=row.buttons_cleared_at is None and row.kind is not TelegramMessageKind.CHANGES_PROMPT,
    )


class TelegramMessageRepository(BaseRepository):
    async def add(
        self, reel_id: uuid.UUID, version: int, chat_id: int, message_id: int, kind: TelegramMessageKind
    ) -> None:
        now = self._clock.now()
        self._session.add(
            TelegramMessage(
                reel_id=reel_id,
                version=version,
                chat_id=chat_id,
                message_id=message_id,
                kind=kind,
                created_at=now,
                updated_at=now,
            )
        )
        await self._session.flush()

    async def get_by_message(self, chat_id: int, message_id: int) -> TelegramMessageRecord | None:
        row = await self._session.scalar(
            select(TelegramMessage).where(
                TelegramMessage.chat_id == chat_id,
                TelegramMessage.message_id == message_id,
                TelegramMessage.deleted_at.is_(None),
            )
        )
        return _record(row) if row else None

    async def with_buttons(
        self, reel_id: uuid.UUID, below_version: int | None = None
    ) -> list[TelegramMessageRecord]:
        """Messages of the reel that still show buttons (optionally only those for versions below one)."""
        query = select(TelegramMessage).where(
            TelegramMessage.reel_id == reel_id,
            TelegramMessage.deleted_at.is_(None),
            TelegramMessage.buttons_cleared_at.is_(None),
            TelegramMessage.kind != TelegramMessageKind.CHANGES_PROMPT,
        )
        if below_version is not None:
            query = query.where(TelegramMessage.version < below_version)
        rows = await self._session.scalars(query.order_by(TelegramMessage.created_at))
        return [_record(r) for r in rows]

    async def mark_cleared(self, chat_id: int, message_id: int) -> None:
        now = self._clock.now()
        await self._session.execute(
            update(TelegramMessage)
            .where(TelegramMessage.chat_id == chat_id, TelegramMessage.message_id == message_id)
            .values(buttons_cleared_at=now, updated_at=now)
        )
