import uuid

import structlog

from reels.dtos.job import JobDto
from reels.enums.job_type import JobType
from reels.services.notification_service import NotificationService
from reels.services.reel_lifecycle_service import ReelLifecycleService

REEL_STEP_TYPES = (JobType.GENERATE_REEL, JobType.REGENERATE_REEL, JobType.PUBLISH_REEL)
PAGE_ALERT_TYPES = (JobType.REFRESH_IG_TOKEN, JobType.PLAN_WEEK)


class JobFailureService:
    """What happens when a job ends for good (Dead or Failed): the reel it served becomes FAILED with the
    reason, and the owner gets a Telegram message. Alert problems never raise — a failed alert must not
    hide the failure it reports."""

    def __init__(self, lifecycle: ReelLifecycleService, notification: NotificationService) -> None:
        self._lifecycle = lifecycle
        self._notification = notification
        self._log = structlog.get_logger()

    async def handle(self, job: JobDto, error: str) -> None:
        try:
            if job.type in REEL_STEP_TYPES:
                reel_id = uuid.UUID(str(job.payload["reel_id"]))
                await self._lifecycle.fail_from_dead_job(job.type, reel_id, error)
                await self._notification.alert_failure(reel_id, error)
            elif job.type in PAGE_ALERT_TYPES:
                await self._notification.alert_page(uuid.UUID(str(job.payload["page_id"])), job.type, error)
        except Exception:
            self._log.warning("job_failure_alert_failed", job_id=str(job.id), exc_info=True)
