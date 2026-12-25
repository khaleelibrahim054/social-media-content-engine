import uuid
from datetime import time

from sqlalchemy import CheckConstraint, ForeignKey, Index, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from reels.constants.limits import WEEKDAY_MAX, WEEKDAY_MIN
from reels.db.base import Entity


class PostingSlot(Entity):
    __tablename__ = "posting_slots"
    __table_args__ = (
        CheckConstraint(f"weekday BETWEEN {WEEKDAY_MIN} AND {WEEKDAY_MAX}", name="weekday_range"),
        UniqueConstraint(
            "page_id", "weekday", "local_time", name="uq_posting_slots_page_id_weekday_local_time"
        ),
        Index("ix_posting_slots_page_id_active", "page_id", "active"),
    )

    page_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("pages.id", ondelete="RESTRICT"))
    weekday: Mapped[int]
    local_time: Mapped[time] = mapped_column(Time(timezone=False))
    active: Mapped[bool] = mapped_column(default=True)
