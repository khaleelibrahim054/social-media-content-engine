from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, Index, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from reels.db.base import Entity
from reels.db.types import enum_type
from reels.enums.job_status import JobStatus
from reels.enums.job_type import JobType


class Job(Entity):
    """Outbox job. `dedupe_key` is unique while the job is Queued or Running."""

    __tablename__ = "jobs"
    __table_args__ = (
        CheckConstraint("attempts >= 0 AND max_attempts >= 1", name="attempts_valid"),
        Index("ix_jobs_status_run_after", "status", "run_after"),
        Index("ix_jobs_type_status", "type", "status"),
        Index("ix_jobs_dedupe_key", "dedupe_key"),
        Index("ix_jobs_created_at", "created_at"),
        Index("ix_jobs_status_locked_at", "status", "locked_at"),
        Index("ix_jobs_status_created_at", "status", "created_at"),
        Index(
            "uq_jobs_dedupe_key_active",
            "dedupe_key",
            unique=True,
            postgresql_where=text("status IN ('Queued', 'Running') AND dedupe_key IS NOT NULL"),
        ),
    )

    type: Mapped[JobType] = mapped_column(enum_type(JobType, "job_type"))
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    status: Mapped[JobStatus] = mapped_column(enum_type(JobStatus, "job_status"), default=JobStatus.QUEUED)
    run_after: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(default=0)
    max_attempts: Mapped[int] = mapped_column(default=3)
    locked_by: Mapped[str | None] = mapped_column(String(128), default=None)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    last_error: Mapped[str | None] = mapped_column(Text, default=None)
    dedupe_key: Mapped[str | None] = mapped_column(String(255), default=None)
