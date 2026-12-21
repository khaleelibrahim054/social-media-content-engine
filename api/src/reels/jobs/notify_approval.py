from reels.dtos.job import JobDto
from reels.jobs.errors import JobPermanentError
from reels.jobs.payload import ensure_ok, uuid_of
from reels.services.notification_service import NotificationService


class NotifyApprovalHandler:
    def __init__(self, service: NotificationService) -> None:
        self._service = service

    async def handle(self, job: JobDto) -> None:
        version = job.payload.get("version")
        if not isinstance(version, int):
            raise JobPermanentError("job payload has no valid version")
        ensure_ok(await self._service.notify_approval(uuid_of(job, "reel_id"), version))
