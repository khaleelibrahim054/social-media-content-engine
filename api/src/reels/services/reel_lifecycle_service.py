import uuid
from typing import Any

from reels.auth.actor import Actor
from reels.clock_protocol import Clock
from reels.constants.audit_actions import AuditAction, AuditEntity
from reels.constants.limits import ERROR_TEXT_MAX_LENGTH, LAST_ERROR_MAX_LENGTH
from reels.domain.reel_workflow import ReelState, ReelWorkflow
from reels.dtos.generation import GeneratedMedia, GenerationInput, PublishInput
from reels.enums.job_type import JobType
from reels.enums.reel_event import ReelEvent
from reels.enums.reel_status import ReelStatus
from reels.repositories.reel_repository import ReelRecord
from reels.repositories.unit_of_work import UnitOfWork, UnitOfWorkFactory
from reels.result import Err, Ok, Result
from reels.services.audit_entries import audit_entry
from reels.services.job_enqueuer import JobEnqueuer
from reels.services.reel_transitioner import ReelTransitioner, reel_key

SKIPPED = "reels.job.skipped"  # the reel moved on (dropped, already done): the job has nothing to do


class ReelLifecycleService:
    """Status changes made by jobs (system actor): start and finish generation, start and finish publishing.

    Each method locks the reel and goes through `ReelWorkflow`. The approval gate lives in `begin_publish`."""

    def __init__(
        self,
        uow_factory: UnitOfWorkFactory,
        clock: Clock,
        transitioner: ReelTransitioner,
        enqueuer: JobEnqueuer,
    ) -> None:
        self._uow = uow_factory
        self._clock = clock
        self._transitioner = transitioner
        self._enqueuer = enqueuer
        self._system = Actor.system()

    # generation
    async def begin_generation(self, reel_id: uuid.UUID) -> Result[GenerationInput]:
        async with self._uow() as uow:
            reel = await uow.reels.get(reel_id, lock=True)
            if reel is None:
                return Err("reels.not_found")
            events: list[ReelEvent]
            if reel.status is ReelStatus.PLANNED:
                events = [ReelEvent.GENERATE]
            elif reel.status in (ReelStatus.GENERATING, ReelStatus.REGENERATING):
                events = []  # resuming after a crash or a retry of the job
            elif reel.status is ReelStatus.FAILED and not self._failed_publish(reel):
                events = [ReelEvent.RETRY]  # the job was retried from the Jobs screen
            else:
                return Err(SKIPPED)
            if events:
                result = await self._transitioner.apply(
                    uow, self._system, reel, events, AuditAction.REEL_GENERATION_STARTED
                )
                if isinstance(result, Err):
                    return result
                reel = result.value
            page = await uow.pages.get(reel.page_id)
            assert page is not None
            versions = await uow.reels.versions(reel_id)
            feedback = await uow.reels.feedback(reel_id)
            await uow.commit()
        return Ok(
            GenerationInput(
                reel_id=reel.id,
                page_id=page.id,
                page_name=page.name,
                page_profile=page.profile,
                brief=reel.brief,
                version=reel.current_version + 1,
                feedback=feedback,
                previous=versions[-1] if versions else None,
            )
        )

    async def complete_generation(
        self,
        reel_id: uuid.UUID,
        script: dict[str, Any],
        caption: str,
        hashtags: list[str],
        changes_summary: str | None = None,
        media: GeneratedMedia | None = None,
    ) -> Result[int]:
        """Stores the new version, applies all pending feedback to it, moves the reel to AWAITING_APPROVAL and
        queues the Telegram notification. Returns the new version number."""
        async with self._uow() as uow:
            reel = await uow.reels.get(reel_id, lock=True)
            if reel is None:
                return Err("reels.not_found")
            result = await self._transitioner.apply(
                uow, self._system, reel, [ReelEvent.GENERATED], AuditAction.REEL_GENERATED
            )
            if isinstance(result, Err):
                return result
            version = result.value.current_version
            await uow.reels.add_version(
                reel_id, version, script, caption, hashtags, changes_summary=changes_summary, media=media
            )
            await uow.reels.update(reel_id, current_version=version)
            await uow.reels.mark_feedback_applied(reel_id, version)
            await self._enqueuer.enqueue(
                uow,
                JobType.NOTIFY_APPROVAL,
                {"reel_id": str(reel_id), "version": version},
                reel_key("notify", reel_id, version),
            )
            await uow.commit()
        return Ok(version)

    async def fail_generation(self, reel_id: uuid.UUID, error: str) -> Result[None]:
        return await self._fail(reel_id, ReelEvent.GENERATION_FAILED, AuditAction.REEL_FAILED, error)

    # publishing
    async def begin_publish(self, reel_id: uuid.UUID) -> Result[PublishInput]:
        """The approval gate. In one transaction, under the reel's row lock: the reel must be APPROVED (or
        already PUBLISHING, when resuming) with its *current* version approved by a user. Otherwise the
        attempt is refused and the refusal is audited."""
        async with self._uow() as uow:
            reel = await uow.reels.get(reel_id, lock=True)
            if reel is None:
                return Err("reels.not_found")
            if reel.status is ReelStatus.PUBLISHED:
                return Err(SKIPPED)
            state = ReelState(reel.status, reel.current_version, reel.approved_version)
            if reel.status is ReelStatus.PUBLISHING:
                if not ReelWorkflow.publish_allowed(state) or reel.approved_by is None:
                    return await self._refuse_publish(uow, reel, "reels.publish.not_approved")
            else:
                if reel.status is ReelStatus.FAILED:
                    events = [ReelEvent.RETRY]  # a requeued job revives its failed reel (back to PUBLISHING)
                    if not self._failed_publish(reel):
                        return await self._refuse_publish(uow, reel, SKIPPED)
                elif reel.status is ReelStatus.APPROVED:
                    events = [ReelEvent.START_PUBLISH]
                else:  # dropped, back in review, ...: the reel moved on, this job has nothing to do
                    return await self._refuse_publish(uow, reel, SKIPPED)
                if reel.approved_by is None:
                    return await self._refuse_publish(uow, reel, "reels.publish.not_approved")
                result = await self._transitioner.apply(
                    uow,
                    self._system,
                    reel,
                    events,
                    AuditAction.REEL_PUBLISH_STARTED,
                    refusal=AuditAction.REEL_PUBLISH_REFUSED,
                )
                if isinstance(result, Err):
                    return result
                await uow.reels.update(reel_id, publish_key=f"{reel_id}:{reel.current_version}")
            page = await uow.pages.get(reel.page_id)
            version = await uow.reels.get_version(reel_id, reel.current_version)
            assert page is not None and version is not None
            await uow.commit()
        return Ok(
            PublishInput(
                reel_id=reel_id,
                version=reel.current_version,
                page_id=page.id,
                ig_user_id=page.ig_user_id,
                ig_access_token_cipher=page.ig_access_token_cipher,
                caption=version.caption,
                hashtags=version.hashtags,
                video_key=version.video_key,
                ig_container_id=reel.ig_container_id,
                ig_media_id=reel.ig_media_id,
                permalink=reel.permalink,
            )
        )

    async def confirm_publish(self, reel_id: uuid.UUID) -> Result[None]:
        """The approval gate again, right before the irreversible `media_publish`: the container may have
        taken minutes to process, so the reel must still be PUBLISHING with its current version approved."""
        async with self._uow() as uow:
            reel = await uow.reels.get(reel_id, lock=True)
            if reel is None:
                return Err("reels.not_found")
            state = ReelState(reel.status, reel.current_version, reel.approved_version)
            if (
                reel.status is ReelStatus.PUBLISHING
                and ReelWorkflow.publish_allowed(state)
                and reel.approved_by is not None
            ):
                return Ok(None)
            await self._refuse_publish(uow, reel, "reels.publish.not_approved")
            return Err("reels.publish.not_approved")

    async def record_container(self, reel_id: uuid.UUID, container_id: str | None) -> None:
        async with self._uow() as uow:
            await uow.reels.update(reel_id, ig_container_id=container_id)
            await uow.commit()

    async def record_media(self, reel_id: uuid.UUID, media_id: str, permalink: str | None) -> None:
        """Saved as soon as Instagram returns it, so a crash before PUBLISHED never causes a second post."""
        async with self._uow() as uow:
            await uow.reels.update(reel_id, ig_media_id=media_id, permalink=permalink)
            await uow.commit()

    async def complete_publish(self, reel_id: uuid.UUID) -> Result[None]:
        async with self._uow() as uow:
            reel = await uow.reels.get(reel_id, lock=True)
            if reel is None:
                return Err("reels.not_found")
            result = await self._transitioner.apply(
                uow,
                self._system,
                reel,
                [ReelEvent.PUBLISHED],
                AuditAction.REEL_PUBLISHED,
                data={"media_id": reel.ig_media_id or "", "permalink": reel.permalink or ""},
            )
            if isinstance(result, Err):
                return result
            await uow.reels.update(reel_id, published_at=self._clock.now())
            await uow.commit()
        return Ok(None)

    async def fail_publish(self, reel_id: uuid.UUID, error: str) -> Result[None]:
        return await self._fail(reel_id, ReelEvent.PUBLISH_FAILED, AuditAction.REEL_FAILED, error)

    async def fail_from_dead_job(self, job_type: JobType, reel_id: uuid.UUID, error: str) -> Result[None]:
        """A job ran out of attempts: the reel it served becomes FAILED (when it is still in that step)."""
        if job_type in (JobType.GENERATE_REEL, JobType.REGENERATE_REEL):
            return await self.fail_generation(reel_id, error)
        if job_type is JobType.PUBLISH_REEL:
            return await self.fail_publish(reel_id, error)
        return Ok(None)

    # helpers
    async def _fail(
        self, reel_id: uuid.UUID, event: ReelEvent, action: AuditAction, error: str
    ) -> Result[None]:
        async with self._uow() as uow:
            reel = await uow.reels.get(reel_id, lock=True)
            if reel is None:
                return Err("reels.not_found")
            result = await self._transitioner.apply(
                uow,
                self._system,
                reel,
                [event],
                action,
                last_error=error[:LAST_ERROR_MAX_LENGTH],
                data={"error": error[:ERROR_TEXT_MAX_LENGTH]},
            )
            if isinstance(result, Err):
                return result
            await uow.commit()
        return Ok(None)

    async def _refuse_publish(
        self, uow: UnitOfWork, reel: ReelRecord, error_key: str
    ) -> Result[PublishInput]:
        data = {
            "status": reel.status.value,
            "version": reel.current_version,
            "approved_version": reel.approved_version,
        }
        await uow.audit.add(
            audit_entry(
                self._system,
                AuditAction.REEL_PUBLISH_REFUSED,
                AuditEntity.REEL,
                reel.id,
                {**data, "error": error_key},
            )
        )
        await uow.commit()
        return Err(error_key)

    @staticmethod
    def _failed_publish(reel: ReelRecord) -> bool:
        target = ReelWorkflow.retry_target(
            ReelState(reel.status, reel.current_version, reel.approved_version)
        )
        return target is ReelStatus.PUBLISHING
