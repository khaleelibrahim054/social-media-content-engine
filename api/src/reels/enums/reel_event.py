from enum import StrEnum


class ReelEvent(StrEnum):
    """What can happen to a reel. `ReelWorkflow` maps (status, event) to the next status."""

    GENERATE = "generate"
    GENERATED = "generated"
    GENERATION_FAILED = "generation_failed"
    APPROVE = "approve"
    REQUEST_CHANGES = "request_changes"
    REGENERATE = "regenerate"
    START_PUBLISH = "start_publish"
    PUBLISHED = "published"
    PUBLISH_FAILED = "publish_failed"
    RETRY = "retry"
    DROP = "drop"


LABELS: dict[ReelEvent, str] = {
    ReelEvent.GENERATE: "enum.reel_event.generate",
    ReelEvent.GENERATED: "enum.reel_event.generated",
    ReelEvent.GENERATION_FAILED: "enum.reel_event.generation_failed",
    ReelEvent.APPROVE: "enum.reel_event.approve",
    ReelEvent.REQUEST_CHANGES: "enum.reel_event.request_changes",
    ReelEvent.REGENERATE: "enum.reel_event.regenerate",
    ReelEvent.START_PUBLISH: "enum.reel_event.start_publish",
    ReelEvent.PUBLISHED: "enum.reel_event.published",
    ReelEvent.PUBLISH_FAILED: "enum.reel_event.publish_failed",
    ReelEvent.RETRY: "enum.reel_event.retry",
    ReelEvent.DROP: "enum.reel_event.drop",
}
