import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from reels.constants.limits import REEL_LENGTH_MAX_SEC, REEL_LENGTH_MIN_SEC
from reels.db.base import Entity
from reels.db.types import enum_type
from reels.enums.plan_item_source import PlanItemSource


class PlanItem(Entity):
    __tablename__ = "plan_items"
    __table_args__ = (
        CheckConstraint(
            f"length_sec BETWEEN {REEL_LENGTH_MIN_SEC} AND {REEL_LENGTH_MAX_SEC}", name="length_sec_range"
        ),
        Index("ix_plan_items_page_id_used_scheduled_at", "page_id", "used", "scheduled_at"),
        Index("ix_plan_items_scheduled_at", "scheduled_at"),
    )

    page_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("pages.id", ondelete="RESTRICT"))
    title: Mapped[str] = mapped_column(String(255))
    goal: Mapped[str] = mapped_column(Text, default="")
    hook: Mapped[str] = mapped_column(Text, default="")
    length_sec: Mapped[int]
    topic: Mapped[str] = mapped_column(String(255), default="")
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    source: Mapped[PlanItemSource] = mapped_column(enum_type(PlanItemSource, "plan_item_source"))
    used: Mapped[bool] = mapped_column(default=False)
