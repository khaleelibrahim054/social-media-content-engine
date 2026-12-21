from reels.dtos.job import JobDto
from reels.jobs.payload import ensure_ok, uuid_of
from reels.services.planning_service import PlanningService


class PlanWeekHandler:
    def __init__(self, service: PlanningService) -> None:
        self._service = service

    async def handle(self, job: JobDto) -> None:
        ensure_ok(await self._service.plan_week(uuid_of(job, "page_id")))
