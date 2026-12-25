import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from reels.db.base import Entity


class TelegramLinkCode(Entity):
    """One-time code a signed-in user sends as `/link <code>` to connect their Telegram account.
    Only the SHA-256 of the code is stored."""

    __tablename__ = "telegram_link_codes"
    __table_args__ = (Index("ix_telegram_link_codes_user_id", "user_id"),)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    code_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
