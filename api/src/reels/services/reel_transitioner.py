import uuid
from typing import Any

from reels.auth.actor import Actor
from reels.clock_protocol import Clock
from reels.constants.audit_actions import AuditAction, AuditEntity
from reels.domain.reel_workflow import ReelState, ReelWorkflow
from reels.enums.reel_event import ReelEvent
from reels.enums.reel_status import ReelStatus
from reels.repositories.reel_repository import ReelRecord
from reels.repositories.unit_of_work import UnitOfWork
from reels.result import Err, Ok, Result
from reels.services.audit_entries import audit_entry


class ReelTransitioner:
    """Applies `ReelWorkflow` events to a stored reel: the only code that writes `reels.status`.

    The caller holds the reel's row lock (`uow.reels.get(..., lock=True)`) and commits."""

    def __init__(self, clock: Clock) -> None:
        self._clock = clock

    async def apply(
        self,
        uow: UnitOfWork,
        actor: Actor,
        reel: ReelRecord,
        events: list[ReelEvent],
        action: AuditAction,
        version: int | None = None,
        reason: str | None = None,
        data: dict[str, Any] | None = None,
        last_error: str | None = None,
        refusal: AuditAction | None = None,
    ) -> Result[ReelRecord]:
        """Runs `events` in order (all must be legal), updates the reel and writes one audit row.
        An illegal step returns `Err`; with `refusal` set the refusal itself is audited and committed."""
        state = ReelState(reel.status, reel.current_version, reel.approved_version)
        for event in events:
            step = ReelWorkflow.transition(state, event, version)
            if isinstance(step, Err):
                if refusal is not None:
                    refusal_data = {"event": event.value, "status": reel.status.value, "version": version}
                    await uow.audit.add(
                        audit_entry(
                            actor,
                            refusal,
                            AuditEntity.REEL,
                            reel.id,
                            {**refusal_data, "error": step.error_key},
                        )
                    )
                    await uow.commit()
                return step
            state = step.value
        values: dict[str, Any] = {
            "status": state.status,
            "current_version": state.current_version,
            "approved_version": state.approved_version,
        }
        if state.approved_version is None:
            values.update(approved_by=None, approved_at=None)
        elif reel.approved_version != state.approved_version:
            values.update(approved_by=actor.user_id, approved_at=self._clock.now())
        if last_error is not None:
            values.update(last_error=last_error, last_error_at=self._clock.now())
        elif state.status in (ReelStatus.AWAITING_APPROVAL, ReelStatus.PUBLISHED):
            values.update(last_error=None, last_error_at=None)
        await uow.reels.update(reel.id, **values)
        payload = {
            "from": reel.status.value,
            "to": state.status.value,
            "events": [e.value for e in events],
            "version": state.current_version,
            **(data or {}),
        }
        await uow.audit.add(audit_entry(actor, action, AuditEntity.REEL, reel.id, payload, reason))
        updated = reel.model_copy(update=values)
        return Ok(updated)


def reel_key(prefix: str, reel_id: uuid.UUID, *parts: object) -> str:
    """Dedupe key such as `generate:<reel>` or `publish:<reel>:<version>`."""
    return ":".join([prefix, str(reel_id), *map(str, parts)])
