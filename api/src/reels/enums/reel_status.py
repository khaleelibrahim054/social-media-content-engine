from enum import StrEnum


class ReelStatus(StrEnum):
    PLANNED = "PLANNED"
    GENERATING = "GENERATING"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
    REGENERATING = "REGENERATING"
    APPROVED = "APPROVED"
    PUBLISHING = "PUBLISHING"
    PUBLISHED = "PUBLISHED"
    FAILED = "FAILED"
    DROPPED = "DROPPED"


LABELS: dict[ReelStatus, str] = {
    ReelStatus.PLANNED: "enum.reel_status.planned",
    ReelStatus.GENERATING: "enum.reel_status.generating",
    ReelStatus.AWAITING_APPROVAL: "enum.reel_status.awaiting_approval",
    ReelStatus.CHANGES_REQUESTED: "enum.reel_status.changes_requested",
    ReelStatus.REGENERATING: "enum.reel_status.regenerating",
    ReelStatus.APPROVED: "enum.reel_status.approved",
    ReelStatus.PUBLISHING: "enum.reel_status.publishing",
    ReelStatus.PUBLISHED: "enum.reel_status.published",
    ReelStatus.FAILED: "enum.reel_status.failed",
    ReelStatus.DROPPED: "enum.reel_status.dropped",
}
