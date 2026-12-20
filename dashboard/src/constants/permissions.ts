export const PERMISSIONS = {
  pagesView: "pages:view",
  pagesManage: "pages:manage",
  plansManage: "plans:manage",
  reelsView: "reels:view",
  reelsApprove: "reels:approve",
  reelsComment: "reels:comment",
  reelsReschedule: "reels:reschedule",
  reelsDrop: "reels:drop",
  reelsRegenerate: "reels:regenerate",
  reelsPublishRetry: "reels:publish_retry",
  metricsView: "metrics:view",
  usersManage: "users:manage",
  rolesManage: "roles:manage",
  auditView: "audit:view",
  settingsManage: "settings:manage",
} as const;

export type Permission = (typeof PERMISSIONS)[keyof typeof PERMISSIONS];
