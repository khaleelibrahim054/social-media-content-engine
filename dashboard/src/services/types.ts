// Wire types of the API (camelCase). One place, shared by every service file.
export type ReelStatus =
  | "PLANNED" | "GENERATING" | "AWAITING_APPROVAL" | "CHANGES_REQUESTED" | "REGENERATING"
  | "APPROVED" | "PUBLISHING" | "PUBLISHED" | "FAILED" | "DROPPED";

export interface Paged<T> { items: T[]; total: number }

export interface RoleSummary { id: string; name: string; systemKey: string | null }
export interface User {
  id: string; email: string; name: string; status: "Invited" | "Active" | "Disabled";
  roles: RoleSummary[]; telegramLinked: boolean; lockedUntil: string | null; createdAt: string;
}
export interface Me { user: User; permissions: string[]; csrfToken: string }
export interface Role extends RoleSummary { description: string; permissions: string[]; userCount: number }
export interface PermissionInfo { key: string; labelKey: string }
export interface ResetLink { user: User; token: string; expiresAt: string }

export interface AuditEntry {
  id: string; createdAt: string; actorUserId: string | null; actorName: string | null; actorKind: string;
  action: string; entityType: string | null; entityId: string | null; data: Record<string, unknown>; reason: string | null;
}

export interface Slot { id: string; weekday: number; localTime: string; active: boolean }
export interface PageBrand { primary: string; secondary: string; font: string }
export interface PageVoice { name: string; defaultEmotion: string; style?: string | null }
export interface PageProfile {
  about: string; audience: string; tone: string; allowManglishWords: boolean; brand: PageBrand; voice: PageVoice;
  cta: string; contentPillars: string[]; doNot: string[]; hashtagsBase: string[];
  reelLengthSec: { min: number; max: number }; assets: string[];
}
export interface Page {
  id: string; name: string; slug: string; timezone: string; profile: PageProfile; igUserId: string | null;
  igConnected: boolean; igTokenExpiresAt: string | null; telegramChatId: number | null; active: boolean; createdAt: string;
}
export interface PageWrite {
  name: string; slug: string; timezone: string; profile: PageProfile; igUserId?: string | null;
  igAccessToken?: string | null; igTokenExpiresAt?: string | null; telegramChatId?: number | null; active: boolean;
}
export interface Asset { name: string; url: string }
export interface TestResult { ok: boolean; detail: string | null }

export interface PlanItem {
  id: string; pageId: string; title: string; goal: string; hook: string; topic: string; lengthSec: number;
  scheduledAt: string | null; source: "Owner" | "Agent"; used: boolean;
}
export interface PlanItemWrite {
  title: string; goal: string; hook: string; topic: string; lengthSec: number; scheduledAt: string | null;
}

export interface Reel {
  id: string; pageId: string; pageName: string; title: string; status: ReelStatus; scheduledAt: string;
  currentVersion: number; approvedVersion: number | null; approvedAt: string | null; publishedAt: string | null;
  permalink: string | null; lastError: string | null; overdue: boolean;
}
export interface ReelVersion {
  version: number; script: Record<string, unknown>; caption: string; hashtags: string[];
  durations: Record<string, unknown>; checkProblems: string[]; videoKey: string | null; previewKey: string | null;
  thumbnailKey: string | null; sizeBytes: number | null; durationSec: number | null; changesSummary: string | null;
  createdAt: string;
}
export interface Feedback {
  id: string; version: number; userId: string | null; source: "Telegram" | "Dashboard"; comment: string;
  appliedInVersion: number | null; createdAt: string;
}
export interface ReelDetail { reel: Reel; brief: Record<string, unknown>; versions: ReelVersion[]; feedback: Feedback[]; timeline: AuditEntry[] }
export interface CalendarItem {
  reelId: string; pageId: string; pageName: string; title: string; status: ReelStatus; scheduledAt: string;
}
export interface MediaUrls { videoUrl: string | null; previewUrl: string | null; thumbnailUrl: string | null }

export interface Job {
  id: string; type: string; payload: Record<string, unknown>; status: "Queued" | "Running" | "Done" | "Failed" | "Dead";
  runAfter: string; attempts: number; maxAttempts: number; lockedBy: string | null; lockedAt: string | null;
  lastError: string | null; dedupeKey: string | null; createdAt: string;
}

export interface Snapshot {
  takenAt: string; views: number; reach: number; likes: number; comments: number; shares: number; saved: number;
  reelsSkipRate: number | null;
}
export interface ReelMetrics {
  reelId: string; pageId: string; title: string; permalink: string | null; publishedAt: string;
  latest: Snapshot | null; engagementRate: number | null; series: Snapshot[];
}
export interface MetricsOverview {
  reels: number; views: number; reach: number; likes: number; comments: number; shares: number; saved: number;
  engagementRate: number | null; skipRate: number | null;
  bestTime: { weekday: number; hour: number; averageViews: number } | null;
  top: ReelMetrics[]; bottom: ReelMetrics[]; dateFrom: string; dateTo: string;
}

export interface RuntimeSettings {
  generateLeadHours: number; remindBeforeHours: number; lateApprovalPolicy: "NextFreeSlot" | "Immediately";
  minPlannedAhead: number; planWeekday: number; planHorizonDays: number; metricsIntervalHours: number;
  metricsWindowDays: number; ttsVoices: string[]; ttsEmotions: string[]; scenePaddingSec: number;
}
export interface IntegrationHealth { name: string; mode: string }
export type { ApiResult, ApiError } from "./api";
