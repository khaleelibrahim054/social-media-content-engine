import uuid
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from reels.db.base import Entity
from reels.db.types import enum_type
from reels.enums.telegram_message_kind import TelegramMessageKind


class TelegramMessage(Entity):
    """A message the bot sent about a reel version: tells which buttons to clear when a new version arrives
    and which reel a force-reply answer belongs to."""

    __tablename__ = "telegram_messages"
    __table_args__ = (
        UniqueConstraint("chat_id", "message_id"),
        Index("ix_telegram_messages_reel_id_version", "reel_id", "version"),
    )

    reel_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("reels.id", ondelete="RESTRICT"))
    version: Mapped[int]
    chat_id: Mapped[int] = mapped_column(BigInteger)
    message_id: Mapped[int] = mapped_column(BigInteger)
    kind: Mapped[TelegramMessageKind] = mapped_column(enum_type(TelegramMessageKind, "telegram_message_kind"))
    buttons_cleared_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
