from enum import StrEnum


class FeedbackSource(StrEnum):
    TELEGRAM = "Telegram"
    DASHBOARD = "Dashboard"


LABELS: dict[FeedbackSource, str] = {
    FeedbackSource.TELEGRAM: "enum.feedback_source.telegram",
    FeedbackSource.DASHBOARD: "enum.feedback_source.dashboard",
}
