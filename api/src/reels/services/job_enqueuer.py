import uuid
from datetime import datetime
from typing import Any

from reels.clock_protocol import Clock
from reels.domain.job_policy import JobPolicies
from reels.enums.job_type import JobType
from reels.repositories.unit_of_work import UnitOfWork


class JobEnqueuer:
    """Adds outbox jobs inside the caller's unit of work, so a state change and its job commit together."""

    def __init__(self, clock: Clock, policies: JobPolicies) -> None:
        self._clock = clock
        self._policies = policies

    async def enqueue(
        self,
        uow: UnitOfWork,
        job_type: JobType,
        payload: dict[str, Any],
        dedupe_key: str | None = None,
        run_after: datetime | None = None,
        once_ever: bool = False,
    ) -> uuid.UUID | None:
        """The new job's id, or None when the dedupe key is already taken (already enqueued)."""
        return await uow.jobs.enqueue(
            job_type,
            payload,
            run_after or self._clock.now(),
            self._policies.policy(job_type).max_attempts,
            dedupe_key,
            once_ever,
        )
