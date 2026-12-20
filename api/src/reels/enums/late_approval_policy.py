from enum import StrEnum


class LateApprovalPolicy(StrEnum):
    NEXT_FREE_SLOT = "NextFreeSlot"
    IMMEDIATELY = "Immediately"


LABELS: dict[LateApprovalPolicy, str] = {
    LateApprovalPolicy.NEXT_FREE_SLOT: "enum.late_approval_policy.next_free_slot",
    LateApprovalPolicy.IMMEDIATELY: "enum.late_approval_policy.immediately",
}
