import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from reels.db.base import Entity
from reels.db.types import enum_type
from reels.enums.reel_status import ReelStatus


class Reel(Entity):
    __tablename__ = "reels"
    __table_args__ = (
        CheckConstraint("current_version >= 0", name="current_version_non_negative"),
        CheckConstraint(
            "approved_version IS NULL OR approved_version <= current_version",
            name="approved_version_not_ahead",
        ),
        Index("ix_reels_status_scheduled_at", "status", "scheduled_at"),
        Index("ix_reels_page_id_scheduled_at", "page_id", "scheduled_at"),
        Index("ix_reels_page_id_published_at", "page_id", "published_at"),
        Index("ix_reels_status_published_at", "status", "published_at"),
        Index("ix_reels_page_id_status_scheduled_at", "page_id", "status", "scheduled_at"),
        Index("ix_reels_page_id_created_at", "page_id", "created_at"),
        Index("ix_reels_plan_item_id", "plan_item_id"),
        Index("ix_reels_approved_by", "approved_by"),
    )

    page_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("pages.id", ondelete="RESTRICT"))
    plan_item_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("plan_items.id", ondelete="RESTRICT"), default=None
    )
    title: Mapped[str] = mapped_column(String(255))
    brief: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    status: Mapped[ReelStatus] = mapped_column(
        enum_type(ReelStatus, "reel_status"), default=ReelStatus.PLANNED
    )
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    current_version: Mapped[int] = mapped_column(default=0)
    approved_version: Mapped[int | None] = mapped_column(default=None)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), default=None
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    reminder_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    ig_container_id: Mapped[str | None] = mapped_column(String(64), default=None)
    ig_media_id: Mapped[str | None] = mapped_column(String(64), default=None)
    permalink: Mapped[str | None] = mapped_column(Text, default=None)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    # "<reel_id>:<version>" — the idempotency key; unique so one version can never be published twice.
    publish_key: Mapped[str | None] = mapped_column(String(80), unique=True, default=None)
    last_error: Mapped[str | None] = mapped_column(Text, default=None)
    last_error_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
