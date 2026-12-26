import uuid

from sqlalchemy import ForeignKey, Index, Text
from sqlalchemy.orm import Mapped, mapped_column

from reels.db.base import Entity
from reels.db.types import enum_type
from reels.enums.feedback_source import FeedbackSource


class Feedback(Entity):
    __tablename__ = "feedback"
    __table_args__ = (
        Index("ix_feedback_reel_id_version", "reel_id", "version"),
        Index("ix_feedback_user_id", "user_id"),
        Index("ix_feedback_created_at", "created_at"),
    )

    reel_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("reels.id", ondelete="RESTRICT"))
    version: Mapped[int]
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), default=None
    )
    source: Mapped[FeedbackSource] = mapped_column(enum_type(FeedbackSource, "feedback_source"))
    comment: Mapped[str] = mapped_column(Text)
    applied_in_version: Mapped[int | None] = mapped_column(default=None)
