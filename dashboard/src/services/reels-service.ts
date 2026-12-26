import { API_ROUTES, withQuery } from "./api-routes";
import { apiClient } from "./api";
import type { CalendarItem, MediaUrls, Paged, Reel, ReelDetail, ReelStatus } from "./types";

export interface ReelQuery {
  pageId?: string | null; status?: ReelStatus | null; from?: string | null; to?: string | null;
  descending?: boolean; limit?: number; offset?: number;
}

export const reelsUrl = (q: ReelQuery) =>
  withQuery(API_ROUTES.reels, { page_id: q.pageId, status: q.status, from: q.from, to: q.to, descending: q.descending, limit: q.limit, offset: q.offset });
export const listReels = (q: ReelQuery) => apiClient<Paged<Reel>>(reelsUrl(q));
export const getReel = (id: string) => apiClient<ReelDetail>(API_ROUTES.reel(id));
export const getReelMedia = (id: string, version: number) => apiClient<MediaUrls>(API_ROUTES.reelMedia(id, version));
export const calendarUrl = (from: string, to: string, pageId?: string | null) => withQuery(API_ROUTES.calendar, { from, to, page: pageId });
export const getCalendar = (from: string, to: string, pageId?: string | null) => apiClient<CalendarItem[]>(calendarUrl(from, to, pageId));

export const approveReel = (id: string, version: number) => apiClient<Reel>(API_ROUTES.reelApprove(id), { method: "POST", body: { version } });
export const commentReel = (id: string, version: number, comment: string) =>
  apiClient<Reel>(API_ROUTES.reelComment(id), { method: "POST", body: { version, comment } });
export const rescheduleReel = (id: string, body: { scheduledAt?: string | null; nextFreeSlot?: boolean }) =>
  apiClient<Reel>(API_ROUTES.reelReschedule(id), { method: "POST", body });
export const dropReel = (id: string, reason: string) => apiClient<Reel>(API_ROUTES.reelDrop(id), { method: "POST", body: { reason } });
export const retryReel = (id: string) => apiClient<Reel>(API_ROUTES.reelRetry(id), { method: "POST" });
export const regenerateReel = (id: string, reason: string) => apiClient<Reel>(API_ROUTES.reelRegenerate(id), { method: "POST", body: { reason } });
