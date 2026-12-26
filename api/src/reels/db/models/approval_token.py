import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from reels.constants.limits import APPROVAL_TOKEN_LENGTH
from reels.db.base import Entity
from reels.db.types import enum_type
from reels.enums.approval_action import ApprovalAction


class ApprovalToken(Entity):
    """Short random token behind a Telegram button (`a:<token>`), bound to one reel version and action."""

    __tablename__ = "approval_tokens"
    __table_args__ = (
        Index("ix_approval_tokens_reel_id_version", "reel_id", "version"),
        Index("ix_approval_tokens_expires_at", "expires_at"),
    )

    token: Mapped[str] = mapped_column(String(APPROVAL_TOKEN_LENGTH), unique=True)
    reel_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("reels.id", ondelete="RESTRICT"))
    version: Mapped[int]
    action: Mapped[ApprovalAction] = mapped_column(enum_type(ApprovalAction, "approval_action"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
