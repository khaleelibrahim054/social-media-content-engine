from enum import StrEnum


class JobType(StrEnum):
    PLAN_WEEK = "PlanWeek"
    GENERATE_REEL = "GenerateReel"
    REGENERATE_REEL = "RegenerateReel"
    NOTIFY_APPROVAL = "NotifyApproval"
    SEND_REMINDER = "SendReminder"
    PUBLISH_REEL = "PublishReel"
    COLLECT_METRICS = "CollectMetrics"
    REFRESH_IG_TOKEN = "RefreshIgToken"
    CLEANUP_STORAGE = "CleanupStorage"


LABELS: dict[JobType, str] = {
    JobType.PLAN_WEEK: "enum.job_type.planweek",
    JobType.GENERATE_REEL: "enum.job_type.generatereel",
    JobType.REGENERATE_REEL: "enum.job_type.regeneratereel",
    JobType.NOTIFY_APPROVAL: "enum.job_type.notifyapproval",
    JobType.SEND_REMINDER: "enum.job_type.sendreminder",
    JobType.PUBLISH_REEL: "enum.job_type.publishreel",
    JobType.COLLECT_METRICS: "enum.job_type.collectmetrics",
    JobType.REFRESH_IG_TOKEN: "enum.job_type.refreshigtoken",
    JobType.CLEANUP_STORAGE: "enum.job_type.cleanupstorage",
}
