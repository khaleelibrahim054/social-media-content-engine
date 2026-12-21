"""The reel state machine (spec §5). The only place that decides which status follows which.

Pure: `ReelWorkflow.transition` takes the reel's state and an event and returns the new state or an `Err`.
Services persist the result; nothing else changes `status`.
"""

from dataclasses import dataclass, replace

from reels.enums.reel_event import ReelEvent
from reels.enums.reel_status import ReelStatus
from reels.result import Err, Ok, Result

S = ReelStatus
E = ReelEvent

# (status, event) -> next status. RETRY and the guarded events are resolved in `transition`.
TRANSITIONS: dict[tuple[ReelStatus, ReelEvent], ReelStatus] = {
    (S.PLANNED, E.GENERATE): S.GENERATING,
    (S.GENERATING, E.GENERATED): S.AWAITING_APPROVAL,
    (S.GENERATING, E.GENERATION_FAILED): S.FAILED,
    (S.AWAITING_APPROVAL, E.APPROVE): S.APPROVED,
    (S.AWAITING_APPROVAL, E.REQUEST_CHANGES): S.CHANGES_REQUESTED,
    (S.CHANGES_REQUESTED, E.REGENERATE): S.REGENERATING,
    (S.AWAITING_APPROVAL, E.REGENERATE): S.REGENERATING,
    (S.APPROVED, E.REGENERATE): S.REGENERATING,
    (S.REGENERATING, E.GENERATED): S.AWAITING_APPROVAL,
    (S.REGENERATING, E.GENERATION_FAILED): S.FAILED,
    (S.APPROVED, E.START_PUBLISH): S.PUBLISHING,
    (S.PUBLISHING, E.PUBLISHED): S.PUBLISHED,
    (S.PUBLISHING, E.PUBLISH_FAILED): S.FAILED,
}

# Drop is allowed from every state before PUBLISHING (and from FAILED).
DROPPABLE = frozenset(
    {S.PLANNED, S.GENERATING, S.AWAITING_APPROVAL, S.CHANGES_REQUESTED, S.REGENERATING, S.APPROVED, S.FAILED}
)
RESCHEDULABLE = DROPPABLE
# Statuses in which a reel still waits for its slot (used for slot conflicts and "planned ahead" counts).
ACTIVE_STATUSES = frozenset(
    {
        S.PLANNED,
        S.GENERATING,
        S.AWAITING_APPROVAL,
        S.CHANGES_REQUESTED,
        S.REGENERATING,
        S.APPROVED,
        S.PUBLISHING,
        S.FAILED,
    }
)
TERMINAL = frozenset({S.PUBLISHED, S.DROPPED})
# A reel holds its posting slot unless it was dropped.
SLOT_HOLDING = frozenset(set(ReelStatus) - {S.DROPPED})


@dataclass(frozen=True, slots=True)
class ReelState:
    status: ReelStatus
    current_version: int
    approved_version: int | None


class ReelWorkflow:
    @staticmethod
    def can_reschedule(status: ReelStatus) -> bool:
        return status in RESCHEDULABLE

    @staticmethod
    def retry_target(state: ReelState) -> ReelStatus:
        """The step a FAILED reel returns to: publishing when its current version is approved, generating
        when no version exists yet, otherwise regenerating."""
        if state.approved_version is not None and state.approved_version == state.current_version:
            return S.PUBLISHING
        if state.current_version == 0:
            return S.GENERATING
        return S.REGENERATING

    @classmethod
    def transition(cls, state: ReelState, event: ReelEvent, version: int | None = None) -> Result[ReelState]:
        """`version` is the version the caller acts on (approve / request changes)."""
        status = state.status
        if event is E.DROP:
            return Ok(replace(state, status=S.DROPPED)) if status in DROPPABLE else cls._illegal()
        if event is E.RETRY:
            if status is not S.FAILED:
                return cls._illegal()
            return Ok(replace(state, status=cls.retry_target(state)))
        target = TRANSITIONS.get((status, event))
        if target is None:
            return cls._illegal()
        if event in (E.APPROVE, E.REQUEST_CHANGES) and version != state.current_version:
            return Err("reels.approve.stale_version" if event is E.APPROVE else "reels.comment.stale_version")
        if event is E.START_PUBLISH and not cls.publish_allowed(state):
            return Err("reels.publish.not_approved")
        if event is E.APPROVE:
            return Ok(replace(state, status=target, approved_version=state.current_version))
        if event is E.REGENERATE:  # a new version is coming: any earlier approval no longer counts
            return Ok(replace(state, status=target, approved_version=None))
        if event is E.GENERATED:
            return Ok(
                replace(
                    state, status=target, current_version=state.current_version + 1, approved_version=None
                )
            )
        return Ok(replace(state, status=target))

    @staticmethod
    def publish_allowed(state: ReelState) -> bool:
        """The approval gate: the current version, and only it, has been approved."""
        return (
            state.status in (S.APPROVED, S.PUBLISHING)
            and state.approved_version is not None
            and state.approved_version == state.current_version
        )

    @staticmethod
    def _illegal() -> Err:
        return Err("reels.transition.illegal")
