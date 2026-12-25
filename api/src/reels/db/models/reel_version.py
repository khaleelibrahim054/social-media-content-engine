import uuid
from typing import Any

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from reels.db.base import Entity


class ReelVersion(Entity):
    __tablename__ = "reel_versions"
    __table_args__ = (
        CheckConstraint("version >= 1", name="version_positive"),
        UniqueConstraint("reel_id", "version", name="uq_reel_versions_reel_id_version"),
        Index("ix_reel_versions_created_by", "created_by"),
    )

    reel_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("reels.id", ondelete="RESTRICT"))
    version: Mapped[int]
    script: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    caption: Mapped[str] = mapped_column(Text, default="")
    hashtags: Mapped[list[str]] = mapped_column(JSONB, default=list)
    durations: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    check_problems: Mapped[list[str]] = mapped_column(JSONB, default=list)
    video_key: Mapped[str | None] = mapped_column(String(255), default=None)
    preview_key: Mapped[str | None] = mapped_column(String(255), default=None)
    thumbnail_key: Mapped[str | None] = mapped_column(String(255), default=None)
    size_bytes: Mapped[int | None] = mapped_column(BigInteger, default=None)
    duration_sec: Mapped[float | None] = mapped_column(default=None)
    changes_summary: Mapped[str | None] = mapped_column(Text, default=None)
    generation_log_key: Mapped[str | None] = mapped_column(String(255), default=None)
    # NULL = created by the system (the generator).
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), default=None
    )
