from reels.enums.job_type import JobType
from reels.jobs.cleanup_storage import CleanupStorageHandler
from reels.jobs.collect_metrics import CollectMetricsHandler
from reels.jobs.generate_reel import GenerateReelHandler
from reels.jobs.handler import JobHandler
from reels.jobs.notify_approval import NotifyApprovalHandler
from reels.jobs.plan_week import PlanWeekHandler
from reels.jobs.publish_reel import PublishReelHandler
from reels.jobs.refresh_ig_token import RefreshIgTokenHandler
from reels.jobs.regenerate_reel import RegenerateReelHandler
from reels.jobs.send_reminder import SendReminderHandler
from reels.services.generation_service import GenerationService
from reels.services.instagram_maintenance_service import InstagramMaintenanceService
from reels.services.notification_service import NotificationService
from reels.services.planning_service import PlanningService
from reels.services.publish_service import PublishService
from reels.services.storage_cleanup_service import StorageCleanupService


def build_registry(
    planning: PlanningService,
    generation: GenerationService,
    notification: NotificationService,
    publish: PublishService,
    maintenance: InstagramMaintenanceService,
    cleanup: StorageCleanupService,
) -> dict[JobType, JobHandler]:
    """One handler per `JobType` — every type has one (a test checks it)."""
    return {
        JobType.PLAN_WEEK: PlanWeekHandler(planning),
        JobType.GENERATE_REEL: GenerateReelHandler(generation),
        JobType.REGENERATE_REEL: RegenerateReelHandler(generation),
        JobType.NOTIFY_APPROVAL: NotifyApprovalHandler(notification),
        JobType.SEND_REMINDER: SendReminderHandler(notification),
        JobType.PUBLISH_REEL: PublishReelHandler(publish),
        JobType.COLLECT_METRICS: CollectMetricsHandler(maintenance),
        JobType.REFRESH_IG_TOKEN: RefreshIgTokenHandler(maintenance),
        JobType.CLEANUP_STORAGE: CleanupStorageHandler(cleanup),
    }
