from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from reels.constants.limits import NAME_MAX_LENGTH
from reels.db.base import Entity


class Page(Entity):
    __tablename__ = "pages"
    __table_args__ = (
        Index("ix_pages_active", "active"),
        Index("ix_pages_ig_token_expires_at", "ig_token_expires_at"),
    )

    name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH))
    slug: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH), unique=True)
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata")
    profile: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    ig_user_id: Mapped[str | None] = mapped_column(String(64), default=None)
    # Fernet ciphertext (APP_ENCRYPTION_KEY); never plaintext.
    ig_access_token: Mapped[str | None] = mapped_column(Text, default=None)
    ig_token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    telegram_chat_id: Mapped[int | None] = mapped_column(BigInteger, default=None)
    active: Mapped[bool] = mapped_column(default=True)
