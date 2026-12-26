import uuid
from collections.abc import Collection
from datetime import datetime
from typing import Any

import uuid6
from sqlalchemy import func, select, text, update
from sqlalchemy.dialects.postgresql import insert as pg_insert

from reels.db.models.job import Job
from reels.dtos.job import JobDto, JobFilter
from reels.enums.job_status import JobStatus
from reels.enums.job_type import JobType
from reels.repositories.base_repository import BaseRepository

ACTIVE_JOB_INDEX_WHERE = text("status IN ('Queued', 'Running') AND dedupe_key IS NOT NULL")


def _dto(j: Job) -> JobDto:
    return JobDto(
        id=j.id,
        type=j.type,
        payload=j.payload,
        status=j.status,
        run_after=j.run_after,
        attempts=j.attempts,
        max_attempts=j.max_attempts,
        locked_by=j.locked_by,
        locked_at=j.locked_at,
        last_error=j.last_error,
        dedupe_key=j.dedupe_key,
        created_at=j.created_at,
    )


class JobRepository(BaseRepository):
    async def enqueue(
        self,
        job_type: JobType,
        payload: dict[str, Any],
        run_after: datetime,
        max_attempts: int,
        dedupe_key: str | None,
        once_ever: bool = False,
    ) -> uuid.UUID | None:
        """Adds a job. Returns None when `dedupe_key` is already held by a Queued/Running job (or, with
        `once_ever`, by any job at all) — the caller's "already enqueued"."""
        if once_ever and dedupe_key is not None:
            existing = await self._session.scalar(
                select(Job.id).where(Job.dedupe_key == dedupe_key, Job.deleted_at.is_(None)).limit(1)
            )
            if existing is not None:
                return None
        now = self._clock.now()
        statement = (
            pg_insert(Job)
            .values(
                id=uuid6.uuid7(),
                type=job_type,
                payload=payload,
                status=JobStatus.QUEUED,
                run_after=run_after,
                attempts=0,
                max_attempts=max_attempts,
                dedupe_key=dedupe_key,
                created_at=now,
                updated_at=now,
            )
            .on_conflict_do_nothing(index_elements=[Job.dedupe_key], index_where=ACTIVE_JOB_INDEX_WHERE)
            .returning(Job.id)
        )
        return await self._session.scalar(statement)

    async def lock_claims(self, key: int) -> None:
        """Serialises claim transactions across workers (held until the transaction ends)."""
        await self._session.execute(select(func.pg_advisory_xact_lock(key)))

    async def claim(
        self,
        worker_id: str,
        excluded_types: Collection[JobType],
        only_types: Collection[JobType] = (),
    ) -> JobDto | None:
        """Takes one due job: row lock with SKIP LOCKED and the Running update in the caller's transaction,
        so two workers never take the same job."""
        now = self._clock.now()
        statement = (
            select(Job)
            .where(Job.status == JobStatus.QUEUED, Job.run_after <= now, Job.deleted_at.is_(None))
            .order_by(Job.run_after, Job.id)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        if excluded_types:
            statement = statement.where(Job.type.not_in(excluded_types))
        if only_types:
            statement = statement.where(Job.type.in_(only_types))
        job = await self._session.scalar(statement)
        if job is None:
            return None
        job.status = JobStatus.RUNNING
        job.locked_by = worker_id
        job.locked_at = now
        job.attempts += 1
        job.updated_at = now
        await self._session.flush()
        return _dto(job)

    async def running_count(self, types: Collection[JobType]) -> int:
        total = await self._session.scalar(
            select(func.count())
            .select_from(Job)
            .where(Job.status == JobStatus.RUNNING, Job.type.in_(types), Job.deleted_at.is_(None))
        )
        return int(total or 0)

    async def _set(self, job_id: uuid.UUID, **values: object) -> None:
        await self._session.execute(
            update(Job).where(Job.id == job_id).values(updated_at=self._clock.now(), **values)
        )

    async def mark_done(self, job_id: uuid.UUID) -> None:
        await self._set(job_id, status=JobStatus.DONE, locked_by=None, locked_at=None, last_error=None)

    async def mark_retry(self, job_id: uuid.UUID, run_after: datetime, error: str) -> None:
        await self._set(
            job_id,
            status=JobStatus.QUEUED,
            run_after=run_after,
            last_error=error,
            locked_by=None,
            locked_at=None,
        )

    async def mark_ended(self, job_id: uuid.UUID, status: JobStatus, error: str) -> None:
        """Dead (attempts used up) or Failed (not retryable)."""
        await self._set(job_id, status=status, last_error=error, locked_by=None, locked_at=None)

    async def requeue(self, job_id: uuid.UUID) -> None:
        await self._set(
            job_id,
            status=JobStatus.QUEUED,
            attempts=0,
            run_after=self._clock.now(),
            locked_by=None,
            locked_at=None,
        )

    async def get(self, job_id: uuid.UUID, lock: bool = False) -> JobDto | None:
        statement = select(Job).where(Job.id == job_id, Job.deleted_at.is_(None))
        if lock:
            statement = statement.with_for_update()
        job = await self._session.scalar(statement)
        return _dto(job) if job else None

    async def stale_running(self, locked_before: datetime) -> list[JobDto]:
        rows = await self._session.scalars(
            select(Job).where(
                Job.status == JobStatus.RUNNING, Job.locked_at < locked_before, Job.deleted_at.is_(None)
            )
        )
        return [_dto(j) for j in rows]

    async def search(self, f: JobFilter) -> tuple[list[JobDto], int]:
        conditions = [Job.deleted_at.is_(None)]
        if f.status:
            conditions.append(Job.status == f.status)
        if f.type:
            conditions.append(Job.type == f.type)
        total = await self._session.scalar(select(func.count()).select_from(Job).where(*conditions))
        rows = await self._session.scalars(
            select(Job)
            .where(*conditions)
            .order_by(Job.created_at.desc(), Job.id)
            .limit(f.limit)
            .offset(f.offset)
        )
        return [_dto(j) for j in rows], int(total or 0)
