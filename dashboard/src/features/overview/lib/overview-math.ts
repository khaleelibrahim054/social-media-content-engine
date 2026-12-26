import { fromZonedTime } from "date-fns-tz";
import { shiftDay } from "@/features/calendar/lib/calendar-math";
import type { CalendarItem } from "@/services/types";

export interface UpcomingGroup {
  pageId: string;
  pageName: string;
  items: CalendarItem[];
}

/** Reels about to go out, grouped per page (pages ordered by name, reels by time). Dropped reels are not "upcoming". */
export function groupUpcoming(items: readonly CalendarItem[]): UpcomingGroup[] {
  const groups = new Map<string, UpcomingGroup>();
  for (const item of items) {
    if (item.status === "DROPPED") continue;
    const group = groups.get(item.pageId) ?? { pageId: item.pageId, pageName: item.pageName, items: [] };
    group.items.push(item);
    groups.set(item.pageId, group);
  }
  return [...groups.values()]
    .map((group) => ({ ...group, items: group.items.sort((a, b) => a.scheduledAt.localeCompare(b.scheduledAt)) }))
    .sort((a, b) => a.pageName.localeCompare(b.pageName));
}

/** Start-of-day boundaries (stable between renders, so they are safe SWR keys). */
export function windowOf(today: string, daysBefore: number, daysAfter: number, timezone: string) {
  return {
    from: fromZonedTime(`${shiftDay(today, -daysBefore)}T00:00:00`, timezone).toISOString(),
    to: fromZonedTime(`${shiftDay(today, daysAfter)}T00:00:00`, timezone).toISOString(),
    days: Array.from({ length: daysBefore + 1 }, (_, i) => shiftDay(today, i - daysBefore)),
  };
}
