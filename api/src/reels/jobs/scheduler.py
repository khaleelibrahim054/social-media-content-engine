import asyncio

import structlog

from reels.services.scheduler_service import SchedulerService


class SchedulerLoop:
    """`reels scheduler`: ticks every SCHEDULER_TICK_SEC. A failing tick is logged and the loop carries on."""

    def __init__(self, service: SchedulerService, tick_sec: float) -> None:
        self._service = service
        self._tick_sec = tick_sec
        self._log = structlog.get_logger()

    async def run_forever(self, stop: asyncio.Event) -> None:
        while not stop.is_set():
            try:
                report = await self._service.tick()
                self._log.info(
                    "scheduler_tick",
                    jobs={k.value: v for k, v in report.jobs.items() if v},
                    reels=report.reels_created,
                )
            except Exception:
                self._log.error("scheduler_tick_failed", exc_info=True)
            try:
                await asyncio.wait_for(stop.wait(), self._tick_sec)
            except TimeoutError:
                continue
