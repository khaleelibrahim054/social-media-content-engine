from enum import StrEnum


class ApprovalAction(StrEnum):
    APPROVE = "approve"
    CHANGES = "changes"
    RESCHEDULE = "reschedule"
    DROP = "drop"
    NEXT_FREE_SLOT = "next_free_slot"


LABELS: dict[ApprovalAction, str] = {
    ApprovalAction.APPROVE: "enum.approval_action.approve",
    ApprovalAction.CHANGES: "enum.approval_action.changes",
    ApprovalAction.RESCHEDULE: "enum.approval_action.reschedule",
    ApprovalAction.DROP: "enum.approval_action.drop",
    ApprovalAction.NEXT_FREE_SLOT: "enum.approval_action.next_free_slot",
}
