import json
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import structlog
import uuid6
from pydantic import TypeAdapter, ValidationError

from reels.auth.actor import Actor
from reels.clock_protocol import Clock
from reels.constants.audit_actions import AuditAction, AuditEntity
from reels.constants.limits import (
    AGENT_OUTPUT_PREVIEW_LENGTH,
    ERROR_TEXT_MAX_LENGTH,
    METRICS_TOP_REELS,
    PLAN_FEEDBACK_DAYS,
    PLAN_HISTORY_LIMIT,
    PLAN_WORK_FOLDER,
)
from reels.domain.planning_summary import history_lines, metrics_summary
from reels.domain.reel_workflow import SLOT_HOLDING
from reels.domain.slots import SlotSpec, free_slots
from reels.domain.timefmt import format_local
from reels.dtos.plan_proposal import PlanProposal
from reels.enums.plan_item_source import PlanItemSource
from reels.integrations.agent.client import AgentClient
from reels.integrations.errors import IntegrationError
from reels.repositories.unit_of_work import UnitOfWork, UnitOfWorkFactory
from reels.result import Err, Ok, Result
from reels.services.audit_entries import audit_entry
from reels.services.performance_mapping import performance_of
from reels.services.reel_creation import create_reel
from reels.services.settings_service import SettingsService

PLAN_COMMAND = "/plan-week"


class PlanningService:
    """`PlanWeek`: the planning agent fills the page's free slots with reels (spec §12). The agent's output is
    validated as a whole; nothing is inserted unless every item is valid and lands in a free slot."""

    def __init__(
        self,
        uow_factory: UnitOfWorkFactory,
        clock: Clock,
        settings: SettingsService,
        agent: AgentClient,
        work_dir: Path,
        agent_timeout_sec: int,
    ) -> None:
        self._uow = uow_factory
        self._clock = clock
        self._settings = settings
        self._agent = agent
        self._work_dir = work_dir
        self._timeout = agent_timeout_sec
        self._system = Actor.system()
        self._log = structlog.get_logger()

    async def plan_week(self, page_id: uuid.UUID) -> Result[int]:
        """Returns how many reels were planned."""
        rt = await self._settings.current()
        now = self._clock.now()
        async with self._uow() as uow:
            page = await uow.pages.get(page_id)
            if page is None or not page.active:
                return Err("pages.not_found")
            specs = [
                SlotSpec(s.weekday, s.local_time) for s in await uow.pages.slots(page_id, active_only=True)
            ]
            free = free_slots(
                specs, page.timezone, now, rt.plan_horizon_days, await self._taken(uow, page_id)
            )
            history = await uow.reels.recent_history(page_id, PLAN_HISTORY_LIMIT)
            records, _ = await uow.metrics.published_with_latest(
                page_id, now - timedelta(days=rt.metrics_window_days), now
            )
            feedback = await uow.reels.feedback_since(page_id, now - timedelta(days=PLAN_FEEDBACK_DAYS))
        if not free:
            return Err("plan.no_free_slots")
        offered = {slot.isoformat(): slot for slot in free}
        workdir = self._work_dir / PLAN_WORK_FOLDER / str(page_id) / uuid6.uuid7().hex
        workdir.mkdir(parents=True, exist_ok=True)
        self._write(
            workdir, "page.json", {"name": page.name, "timezone": page.timezone, "profile": page.profile}
        )
        self._write(
            workdir,
            "slots.json",
            [{"id": k, "starts_at": k, "local": format_local(v, page.timezone)} for k, v in offered.items()],
        )
        measured = [(p, r.title, r.brief) for r in records if (p := performance_of(r)) is not None]
        self._write(workdir, "metrics_summary.json", metrics_summary(measured, METRICS_TOP_REELS))
        self._write(
            workdir,
            "feedback_summary.json",
            [{"comment": comment, "source": source.value} for comment, source in feedback],
        )
        self._write(workdir, "history.json", history_lines(history))
        run = await self._agent.run(PLAN_COMMAND, workdir, self._timeout)
        if not run.ok:
            raise IntegrationError(f"planning agent failed: {run.output[:AGENT_OUTPUT_PREVIEW_LENGTH]}")
        proposals = self._read_plan(workdir, set(offered))
        if isinstance(proposals, Err):
            return proposals
        async with self._uow() as uow:
            taken = {t.isoformat() for t in await self._taken(uow, page_id)}
            if taken & {offered[p.slot_id].isoformat() for p in proposals.value}:
                return Err("plan.slots_taken")  # another run or the owner took a slot meanwhile
            for proposal in proposals.value:
                when = offered[proposal.slot_id]
                brief = {
                    "title": proposal.title,
                    "goal": proposal.goal,
                    "hook": proposal.hook,
                    "topic": proposal.topic,
                    "length_sec": proposal.length_sec,
                }
                item_id = await uow.plan_items.add(
                    page_id,
                    proposal.title,
                    proposal.goal,
                    proposal.hook,
                    proposal.length_sec,
                    proposal.topic,
                    when,
                    PlanItemSource.AGENT,
                    True,
                )
                await create_reel(uow, self._system, page_id, proposal.title, brief, when, item_id)
            await uow.audit.add(
                audit_entry(
                    self._system,
                    AuditAction.PLAN_GENERATED,
                    AuditEntity.PAGE,
                    page_id,
                    {"items": len(proposals.value)},
                )
            )
            await uow.commit()
        return Ok(len(proposals.value))

    @staticmethod
    async def _taken(uow: UnitOfWork, page_id: uuid.UUID) -> list[datetime]:
        held = await uow.reels.scheduled_times(page_id, SLOT_HOLDING)
        reserved = [i.scheduled_at for i in await uow.plan_items.unused_for_page(page_id) if i.scheduled_at]
        return [*held, *reserved]

    def _read_plan(self, workdir: Path, offered: set[str]) -> Result[list[PlanProposal]]:
        try:
            raw = json.loads((workdir / "plan.json").read_text(encoding="utf-8"))
            if isinstance(raw, dict):  # the command documents {"items": [...]}; a bare list is accepted too
                raw = raw.get("items")
            proposals = TypeAdapter(list[PlanProposal]).validate_python(raw)
        except (OSError, ValueError, ValidationError) as error:
            self._log.warning("plan_invalid_output", error=str(error)[:ERROR_TEXT_MAX_LENGTH])
            return Err("plan.invalid_output")
        slots = [p.slot_id for p in proposals]
        if not proposals or len(set(slots)) != len(slots) or not set(slots) <= offered:
            self._log.warning("plan_invalid_slots", slots=slots)
            return Err("plan.invalid_output")
        return Ok(proposals)

    @staticmethod
    def _write(directory: Path, name: str, data: Any) -> None:
        (directory / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
