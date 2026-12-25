import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from reels.db.base import Entity


class MetricSnapshot(Entity):
    """What Instagram returned at `taken_at` — the only stored metrics (everything else is derived)."""

    __tablename__ = "metric_snapshots"
    __table_args__ = (Index("ix_metric_snapshots_reel_id_taken_at", "reel_id", "taken_at"),)

    reel_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("reels.id", ondelete="RESTRICT"))
    taken_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    views: Mapped[int] = mapped_column(default=0)
    reach: Mapped[int] = mapped_column(default=0)
    likes: Mapped[int] = mapped_column(default=0)
    comments: Mapped[int] = mapped_column(default=0)
    shares: Mapped[int] = mapped_column(default=0)
    saved: Mapped[int] = mapped_column(default=0)
    reels_skip_rate: Mapped[float | None] = mapped_column(default=None)
    raw: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
