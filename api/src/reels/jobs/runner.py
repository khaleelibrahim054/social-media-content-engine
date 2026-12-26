import asyncio
import os
import socket
from collections.abc import Awaitable, Callable, Collection

import structlog

from reels.domain.job_policy import JobPolicies
from reels.dtos.job import JobDto
from reels.enums.job_status import JobStatus
from reels.enums.job_type import JobType
from reels.jobs.errors import JobPermanentError
from reels.jobs.handler import JobHandler
from reels.services.job_failure_service import JobFailureService
from reels.services.job_service import JobService

Sleep = Callable[[float], Awaitable[None]]


class JobRunner:
    """The worker (`reels worker`): claims one due job at a time (`FOR UPDATE SKIP LOCKED`), runs its handler
    under the type's timeout, and records the outcome — Done, retry with backoff, Dead or Failed."""

    def __init__(
        self,
        jobs: JobService,
        handlers: dict[JobType, JobHandler],
        failures: JobFailureService,
        policies: JobPolicies,
        poll_sec: float,
        worker_name: str | None = None,
        only_types: Collection[JobType] = (),
    ) -> None:
        self._only_types = tuple(only_types)
        self._jobs = jobs
        self._handlers = handlers
        self._failures = failures
        self._policies = policies
        self._poll_sec = poll_sec
        self._worker_name = worker_name or f"{socket.gethostname()}-{os.getpid()}"
        self._log = structlog.get_logger()

    async def run_once(self, worker_id: str | None = None) -> bool:
        """Runs at most one job. True when a job was claimed."""
        await self._jobs.recover_stale()
        job = await self._jobs.claim_next(worker_id or self._worker_name, self._only_types)
        if job is None:
            return False
        structlog.contextvars.bind_contextvars(job_id=str(job.id), job_type=job.type.value)
        try:
            await self._run(job)
        finally:
            structlog.contextvars.unbind_contextvars("job_id", "job_type")
        return True

    async def _run(self, job: JobDto) -> None:
        handler = self._handlers.get(job.type)
        if handler is None:
            await self._end(job, f"no handler for {job.type.value}", retryable=False)
            return
        timeout = self._policies.policy(job.type).timeout_sec
        try:
            await asyncio.wait_for(handler.handle(job), timeout)
        except JobPermanentError as error:
            await self._end(job, str(error), retryable=False)
        except TimeoutError:
            await self._end(job, f"timed out after {timeout}s", retryable=True)
        except Exception as error:
            self._log.warning("job_failed", attempt=job.attempts, exc_info=True)
            await self._end(job, f"{type(error).__name__}: {error}", retryable=True)
        else:
            await self._jobs.complete(job.id)
            self._log.info("job_done")

    async def _end(self, job: JobDto, error: str, retryable: bool) -> None:
        status = await self._jobs.fail(job, error, retryable)
        if status in (JobStatus.DEAD, JobStatus.FAILED):
            self._log.error("job_ended", status=status.value, error=error)
            await self._failures.handle(job, error)

    async def run_forever(self, stop: asyncio.Event, loops: int = 1) -> None:
        async def loop(index: int) -> None:
            while not stop.is_set():
                if not await self.run_once(f"{self._worker_name}-{index}"):
                    await _wait(stop, self._poll_sec)

        await asyncio.gather(*(loop(i) for i in range(loops)))


async def _wait(stop: asyncio.Event, seconds: float) -> None:
    try:
        await asyncio.wait_for(stop.wait(), seconds)
    except TimeoutError:
        return
