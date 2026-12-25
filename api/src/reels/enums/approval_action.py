from enum import StrEnum


class ApprovalAction(StrEnum):
    APPROVE = "approve"
    CHANGES = "changes"
    RESCHEDULE = "reschedule"
    DROP = "drop"
    NEXT_FREE_SLOT = "next_free_slot"
    PLUS_ONE_DAY = "plus_one_day"


LABELS: dict[ApprovalAction, str] = {
    ApprovalAction.APPROVE: "enum.approval_action.approve",
    ApprovalAction.CHANGES: "enum.approval_action.changes",
    ApprovalAction.RESCHEDULE: "enum.approval_action.reschedule",
    ApprovalAction.DROP: "enum.approval_action.drop",
    ApprovalAction.NEXT_FREE_SLOT: "enum.approval_action.next_free_slot",
    ApprovalAction.PLUS_ONE_DAY: "enum.approval_action.plus_one_day",
}
