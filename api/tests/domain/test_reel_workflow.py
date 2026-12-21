import itertools

import pytest

from reels.domain.reel_workflow import DROPPABLE, RESCHEDULABLE, TRANSITIONS, ReelState, ReelWorkflow
from reels.enums.reel_event import ReelEvent
from reels.enums.reel_status import ReelStatus
from reels.result import Err, Ok

S = ReelStatus
E = ReelEvent


def state(status: ReelStatus, current: int = 1, approved: int | None = None) -> ReelState:
    return ReelState(status, current, approved)


def go(
    status: ReelStatus,
    event: ReelEvent,
    current: int = 1,
    approved: int | None = None,
    version: int | None = None,
):  # noqa: ANN201
    return ReelWorkflow.transition(state(status, current, approved), event, version)


@pytest.mark.parametrize(("status", "event"), sorted(TRANSITIONS, key=str))
def test_every_legal_transition(status: ReelStatus, event: ReelEvent) -> None:
    approved = 1 if event is E.START_PUBLISH else None
    version = 1 if event in (E.APPROVE, E.REQUEST_CHANGES) else None
    result = go(status, event, approved=approved, version=version)
    assert isinstance(result, Ok), result
    assert result.value.status is TRANSITIONS[(status, event)]


def test_every_other_status_event_pair_is_illegal() -> None:
    legal = set(TRANSITIONS) | {(s, E.DROP) for s in DROPPABLE} | {(S.FAILED, E.RETRY)}
    for status, event in itertools.product(ReelStatus, ReelEvent):
        if (status, event) in legal:
            continue
        result = go(status, event, approved=1, version=1)
        assert result == Err("reels.transition.illegal"), (status, event)


def test_drop_is_allowed_before_publishing_and_never_after() -> None:
    for status in (
        S.PLANNED,
        S.GENERATING,
        S.AWAITING_APPROVAL,
        S.CHANGES_REQUESTED,
        S.REGENERATING,
        S.APPROVED,
        S.FAILED,
    ):
        assert isinstance(go(status, E.DROP), Ok)
    for status in (S.PUBLISHING, S.PUBLISHED, S.DROPPED):
        assert isinstance(go(status, E.DROP), Err)


def test_reschedule_is_allowed_exactly_where_the_spec_says() -> None:
    assert {
        S.PLANNED,
        S.GENERATING,
        S.AWAITING_APPROVAL,
        S.CHANGES_REQUESTED,
        S.REGENERATING,
        S.APPROVED,
        S.FAILED,
    } == RESCHEDULABLE
    assert not ReelWorkflow.can_reschedule(S.PUBLISHING)
    assert not ReelWorkflow.can_reschedule(S.PUBLISHED)


def test_approving_an_old_version_is_refused_as_stale() -> None:
    assert go(S.AWAITING_APPROVAL, E.APPROVE, current=2, version=1) == Err("reels.approve.stale_version")
    ok = go(S.AWAITING_APPROVAL, E.APPROVE, current=2, version=2)
    assert isinstance(ok, Ok) and ok.value.approved_version == 2


def test_commenting_on_an_old_version_is_refused_as_stale() -> None:
    assert go(S.AWAITING_APPROVAL, E.REQUEST_CHANGES, current=3, version=2) == Err(
        "reels.comment.stale_version"
    )


def test_a_new_version_clears_the_approval() -> None:
    result = go(S.REGENERATING, E.GENERATED, current=1, approved=1)
    assert isinstance(result, Ok)
    assert result.value.current_version == 2 and result.value.approved_version is None


def test_regenerating_an_approved_reel_clears_the_approval_at_once() -> None:
    result = go(S.APPROVED, E.REGENERATE, current=1, approved=1)
    assert isinstance(result, Ok) and result.value.approved_version is None


def test_publish_start_needs_the_current_version_approved() -> None:
    assert go(S.APPROVED, E.START_PUBLISH, current=2, approved=1) == Err("reels.publish.not_approved")
    assert go(S.APPROVED, E.START_PUBLISH, current=2, approved=None) == Err("reels.publish.not_approved")
    assert isinstance(go(S.APPROVED, E.START_PUBLISH, current=2, approved=2), Ok)


@pytest.mark.parametrize(
    ("current", "approved", "target"),
    [(0, None, S.GENERATING), (2, None, S.REGENERATING), (2, 2, S.PUBLISHING)],
)
def test_retry_returns_a_failed_reel_to_the_step_that_failed(
    current: int, approved: int | None, target: ReelStatus
) -> None:
    result = go(S.FAILED, E.RETRY, current=current, approved=approved)
    assert isinstance(result, Ok) and result.value.status is target


def test_retry_only_applies_to_failed_reels() -> None:
    assert go(S.AWAITING_APPROVAL, E.RETRY) == Err("reels.transition.illegal")
