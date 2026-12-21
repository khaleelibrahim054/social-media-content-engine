from reels.dtos.job import JobDto
from reels.jobs.payload import ensure_ok, uuid_of
from reels.services.publish_service import PublishService


class PublishReelHandler:
    def __init__(self, service: PublishService) -> None:
        self._service = service

    async def handle(self, job: JobDto) -> None:
        ensure_ok(await self._service.publish(uuid_of(job, "reel_id")))
