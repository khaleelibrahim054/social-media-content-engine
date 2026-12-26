import uuid
from collections.abc import Collection
from datetime import timedelta

from reels.auth.actor import Actor
from reels.clock_protocol import Clock
from reels.constants.audit_actions import AuditAction, AuditEntity
from reels.constants.limits import JOB_CLAIM_LOCK_KEY, JOB_ERROR_MAX_LENGTH, JOB_STALE_GRACE_SEC
from reels.constants.permissions import Permission
from reels.domain.job_policy import GENERATION_TYPES, JobPolicies
from reels.dtos.job import JobDto, JobFilter, JobPageDto
from reels.enums.job_status import JobStatus
from reels.enums.job_type import JobType
from reels.repositories.unit_of_work import UnitOfWorkFactory
from reels.result import Err, Ok, Result
from reels.services.audit_entries import audit_entry


class JobService:
    """The outbox from the worker's side: claim, complete, fail with backoff, recover, list, retry."""

    def __init__(self, uow_factory: UnitOfWorkFactory, clock: Clock, policies: JobPolicies) -> None:
        self._uow = uow_factory
        self._clock = clock
        self._policies = policies

    async def claim_next(self, worker_id: str, only_types: Collection[JobType] = ()) -> JobDto | None:
        async with self._uow() as uow:
            await uow.jobs.lock_claims(JOB_CLAIM_LOCK_KEY)  # so the concurrency count below cannot race
            running = await uow.jobs.running_count(GENERATION_TYPES)
            job = await uow.jobs.claim(worker_id, self._policies.saturated_types(running), only_types)
            await uow.commit()
        return job

    async def complete(self, job_id: uuid.UUID) -> None:
        async with self._uow() as uow:
            await uow.jobs.mark_done(job_id)
            await uow.commit()

    async def fail(self, job: JobDto, error: str, retryable: bool = True) -> JobStatus:
        """Records a failed run. Retryable and attempts left → Queued after exponential backoff; attempts
        used up → Dead; not retryable → Failed. Returns the job's new status."""
        message = error[:JOB_ERROR_MAX_LENGTH]
        async with self._uow() as uow:
            current = await uow.jobs.get(job.id, lock=True)
            if current is None or current.status is not JobStatus.RUNNING:
                return current.status if current else JobStatus.FAILED
            if retryable and current.attempts < current.max_attempts:
                delay = self._policies.backoff_sec(current.attempts)
                await uow.jobs.mark_retry(job.id, self._clock.now() + timedelta(seconds=delay), message)
                await uow.commit()
                return JobStatus.QUEUED
            status = JobStatus.DEAD if retryable else JobStatus.FAILED
            await uow.jobs.mark_ended(job.id, status, message)
            data = {
                "type": job.type.value,
                "attempts": current.attempts,
                "error": message,
                "status": status.value,
            }
            await uow.audit.add(
                audit_entry(Actor.system(), AuditAction.JOB_DEAD, AuditEntity.JOB, job.id, data)
            )
            await uow.commit()
            return status

    async def recover_stale(self) -> int:
        """Jobs left Running by a crashed worker (past their type's timeout plus a grace) are failed like any
        other run, so they retry or die. Returns how many were recovered."""
        now = self._clock.now()
        async with self._uow() as uow:
            running = await uow.jobs.stale_running(now - timedelta(seconds=JOB_STALE_GRACE_SEC))
        count = 0
        for job in running:
            limit = self._policies.policy(job.type).timeout_sec + JOB_STALE_GRACE_SEC
            if job.locked_at and (now - job.locked_at).total_seconds() > limit:
                await self.fail(job, "worker stopped before the job finished")
                count += 1
        return count

    async def list_jobs(self, f: JobFilter) -> JobPageDto:
        async with self._uow() as uow:
            items, total = await uow.jobs.search(f)
        return JobPageDto(items=items, total=total)

    async def retry(self, actor: Actor, job_id: uuid.UUID) -> Result[JobDto]:
        if not actor.can(Permission.SETTINGS_MANAGE):
            return Err("auth.forbidden")
        async with self._uow() as uow:
            job = await uow.jobs.get(job_id, lock=True)
            if job is None:
                return Err("jobs.not_found")
            if job.status not in (JobStatus.FAILED, JobStatus.DEAD):
                return Err("jobs.not_retryable")
            await uow.jobs.requeue(job_id)
            await uow.audit.add(
                audit_entry(
                    actor,
                    AuditAction.JOB_RETRIED,
                    AuditEntity.JOB,
                    job_id,
                    {"type": job.type.value, "was": job.status.value},
                )
            )
            await uow.commit()
            updated = await uow.jobs.get(job_id)
        assert updated is not None
        return Ok(updated)
