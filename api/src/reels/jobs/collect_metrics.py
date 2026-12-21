from reels.dtos.job import JobDto
from reels.jobs.payload import ensure_ok, uuid_of
from reels.services.instagram_maintenance_service import InstagramMaintenanceService


class CollectMetricsHandler:
    def __init__(self, service: InstagramMaintenanceService) -> None:
        self._service = service

    async def handle(self, job: JobDto) -> None:
        ensure_ok(await self._service.collect_metrics(uuid_of(job, "reel_id")))
