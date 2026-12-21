from reels.dtos.job import JobDto
from reels.jobs.payload import ensure_ok, uuid_of
from reels.services.notification_service import NotificationService


class SendReminderHandler:
    def __init__(self, service: NotificationService) -> None:
        self._service = service

    async def handle(self, job: JobDto) -> None:
        missed = bool(job.payload.get("missed", False))
        ensure_ok(await self._service.send_reminder(uuid_of(job, "reel_id"), missed))
