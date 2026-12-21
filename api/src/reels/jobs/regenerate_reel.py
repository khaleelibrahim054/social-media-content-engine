from reels.dtos.job import JobDto
from reels.jobs.payload import ensure_ok, uuid_of
from reels.services.generation_service import GenerationService


class RegenerateReelHandler:
    def __init__(self, service: GenerationService) -> None:
        self._service = service

    async def handle(self, job: JobDto) -> None:
        ensure_ok(await self._service.generate(uuid_of(job, "reel_id")))
