import uuid
from datetime import datetime
from typing import Any

from pydantic import Field

from reels.constants.limits import PAGE_SIZE_DEFAULT, PAGE_SIZE_MAX
from reels.dtos.base import CamelModel
from reels.enums.job_status import JobStatus
from reels.enums.job_type import JobType


class JobDto(CamelModel):
    id: uuid.UUID
    type: JobType
    payload: dict[str, Any]
    status: JobStatus
    run_after: datetime
    attempts: int
    max_attempts: int
    locked_by: str | None
    locked_at: datetime | None
    last_error: str | None
    dedupe_key: str | None
    created_at: datetime


class JobFilter(CamelModel):
    status: JobStatus | None = None
    type: JobType | None = None
    limit: int = Field(default=PAGE_SIZE_DEFAULT, ge=1, le=PAGE_SIZE_MAX)
    offset: int = Field(default=0, ge=0)


class JobPageDto(CamelModel):
    items: list[JobDto]
    total: int
