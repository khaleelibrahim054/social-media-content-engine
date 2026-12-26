import type { BadgeTone } from "@/components/ui/badge";
import type { ReelStatus } from "@/services/types";

export const REEL_STATUSES: readonly ReelStatus[] = [
  "PLANNED", "GENERATING", "AWAITING_APPROVAL", "CHANGES_REQUESTED", "REGENERATING",
  "APPROVED", "PUBLISHING", "PUBLISHED", "FAILED", "DROPPED",
];

export const REEL_STATUS_LABELS: Record<ReelStatus, string> = {
  PLANNED: "enum.reel_status.planned",
  GENERATING: "enum.reel_status.generating",
  AWAITING_APPROVAL: "enum.reel_status.awaiting_approval",
  CHANGES_REQUESTED: "enum.reel_status.changes_requested",
  REGENERATING: "enum.reel_status.regenerating",
  APPROVED: "enum.reel_status.approved",
  PUBLISHING: "enum.reel_status.publishing",
  PUBLISHED: "enum.reel_status.published",
  FAILED: "enum.reel_status.failed",
  DROPPED: "enum.reel_status.dropped",
};

export const REEL_STATUS_TONES: Record<ReelStatus, BadgeTone> = {
  PLANNED: "muted", GENERATING: "info", AWAITING_APPROVAL: "warning", CHANGES_REQUESTED: "warning",
  REGENERATING: "info", APPROVED: "success", PUBLISHING: "info", PUBLISHED: "success", FAILED: "danger", DROPPED: "muted",
};

/** Calendar block colours per status (whole class names, so Tailwind sees them). */
export const REEL_STATUS_BLOCK: Record<ReelStatus, string> = {
  PLANNED: "border-neutral-400 bg-neutral-100 text-neutral-900",
  GENERATING: "border-blue-400 bg-blue-50 text-blue-900",
  AWAITING_APPROVAL: "border-amber-400 bg-amber-50 text-amber-900",
  CHANGES_REQUESTED: "border-orange-400 bg-orange-50 text-orange-900",
  REGENERATING: "border-blue-400 bg-blue-50 text-blue-900",
  APPROVED: "border-green-500 bg-green-50 text-green-900",
  PUBLISHING: "border-indigo-400 bg-indigo-50 text-indigo-900",
  PUBLISHED: "border-green-700 bg-green-100 text-green-950",
  FAILED: "border-red-500 bg-red-50 text-red-900",
  DROPPED: "border-neutral-300 bg-neutral-50 text-neutral-600",
};

export const JOB_STATUSES = ["Queued", "Running", "Done", "Failed", "Dead"] as const;
export const JOB_TYPES = [
  "PlanWeek", "GenerateReel", "RegenerateReel", "NotifyApproval", "SendReminder", "PublishReel",
  "CollectMetrics", "RefreshIgToken", "CleanupStorage",
] as const;
export const BRAND_FONTS = ["Manjari", "Noto Sans Malayalam"] as const;
export const WEEKDAYS = [0, 1, 2, 3, 4, 5, 6] as const;
export const WEEKDAY_KEYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"] as const;

export const JOB_STATUS_LABELS: Record<(typeof JOB_STATUSES)[number], string> = {
  Queued: "enum.job_status.queued",
  Running: "enum.job_status.running",
  Done: "enum.job_status.done",
  Failed: "enum.job_status.failed",
  Dead: "enum.job_status.dead",
};

export const JOB_TYPE_LABELS: Record<(typeof JOB_TYPES)[number], string> = {
  PlanWeek: "enum.job_type.planweek",
  GenerateReel: "enum.job_type.generatereel",
  RegenerateReel: "enum.job_type.regeneratereel",
  NotifyApproval: "enum.job_type.notifyapproval",
  SendReminder: "enum.job_type.sendreminder",
  PublishReel: "enum.job_type.publishreel",
  CollectMetrics: "enum.job_type.collectmetrics",
  RefreshIgToken: "enum.job_type.refreshigtoken",
  CleanupStorage: "enum.job_type.cleanupstorage",
};

export const USER_STATUS_LABELS = {
  Invited: "enum.user_status.invited",
  Active: "enum.user_status.active",
  Disabled: "enum.user_status.disabled",
} as const;

export const LATE_APPROVAL_POLICIES = ["NextFreeSlot", "Immediately"] as const;
export const LATE_APPROVAL_POLICY_LABELS: Record<(typeof LATE_APPROVAL_POLICIES)[number], string> = {
  NextFreeSlot: "enum.late_approval_policy.next_free_slot",
  Immediately: "enum.late_approval_policy.immediately",
};
