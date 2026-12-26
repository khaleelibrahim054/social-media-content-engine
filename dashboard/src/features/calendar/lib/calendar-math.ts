import { addDays, addMonths } from "date-fns";
import { formatInTimeZone, fromZonedTime } from "date-fns-tz";
import type { CalendarItem, ReelStatus } from "@/services/types";

export type CalendarMode = "week" | "month";

const KEY = "yyyy-MM-dd";
const UTC = "UTC";
/** Statuses past the point where a slot can still be moved. */
export const LOCKED_STATUSES: readonly ReelStatus[] = ["PUBLISHING", "PUBLISHED", "DROPPED"];

// Calendar days are plain `yyyy-MM-dd` keys; arithmetic is done on UTC midnights so DST never shifts a day.
const parse = (day: string): Date => new Date(`${day}T00:00:00Z`);
const key = (date: Date): string => formatInTimeZone(date, UTC, KEY);

export const todayKey = (nowDate: Date, timezone: string): string => formatInTimeZone(nowDate, timezone, KEY);
export const shiftDay = (day: string, days: number): string => key(addDays(parse(day), days));

export const mondayOf = (day: string): string => {
  const weekday = (parse(day).getUTCDay() + 6) % 7; // 0 = Monday
  return shiftDay(day, -weekday);
};

/** The days a grid shows: one week, or the full Monday-first weeks covering the month. */
export function daysOf(mode: CalendarMode, cursor: string): string[] {
  if (mode === "week") {
    const start = mondayOf(cursor);
    return Array.from({ length: 7 }, (_, i) => shiftDay(start, i));
  }
  const first = `${cursor.slice(0, 7)}-01`;
  const last = key(addDays(addMonths(parse(first), 1), -1));
  const start = mondayOf(first);
  const count = Math.round((parse(mondayOf(last)).getTime() - parse(start).getTime()) / 86_400_000) + 7;
  return Array.from({ length: count }, (_, i) => shiftDay(start, i));
}

export const stepCursor = (mode: CalendarMode, cursor: string, direction: 1 | -1): string =>
  mode === "week" ? shiftDay(cursor, 7 * direction) : key(addMonths(parse(`${cursor.slice(0, 7)}-01`), direction));

/** The UTC range the API is asked for: from the start of the first day to the end of the last, in `timezone`. */
export function rangeOf(days: readonly string[], timezone: string): { from: string; to: string } {
  return {
    from: fromZonedTime(`${days[0]}T00:00:00`, timezone).toISOString(),
    to: fromZonedTime(`${shiftDay(days[days.length - 1], 1)}T00:00:00`, timezone).toISOString(),
  };
}

export const dayOfItem = (item: CalendarItem, timezone: string): string => formatInTimeZone(new Date(item.scheduledAt), timezone, KEY);
export const timeOfItem = (item: CalendarItem, timezone: string): string => formatInTimeZone(new Date(item.scheduledAt), timezone, "HH:mm");

export const groupByDay = (
  items: readonly CalendarItem[], timezoneOf: (pageId: string) => string,
): Map<string, CalendarItem[]> => {
  const groups = new Map<string, CalendarItem[]>();
  for (const item of [...items].sort((a, b) => a.scheduledAt.localeCompare(b.scheduledAt))) {
    const day = dayOfItem(item, timezoneOf(item.pageId));
    groups.set(day, [...(groups.get(day) ?? []), item]);
  }
  return groups;
};

export interface RescheduleRequest {
  reelId: string;
  scheduledAt: string;
}

/** Dropping on another day keeps the local time of day; same day (or no target) is no change. */
export function rescheduleTarget(item: CalendarItem, targetDay: string | null, timezone: string): RescheduleRequest | null {
  if (!targetDay || targetDay === dayOfItem(item, timezone)) return null;
  return { reelId: item.reelId, scheduledAt: fromZonedTime(`${targetDay}T${timeOfItem(item, timezone)}:00`, timezone).toISOString() };
}

interface DragEndLike {
  active: { id: string | number };
  over: { id: string | number } | null;
}

/** The pure drag-end handler: finds the dragged item and returns the reschedule call to make, if any. */
export function handleDragEnd(
  event: DragEndLike, items: readonly CalendarItem[], timezoneOf: (pageId: string) => string,
): RescheduleRequest | null {
  const item = items.find((candidate) => candidate.reelId === event.active.id);
  if (!item || !event.over) return null;
  if (LOCKED_STATUSES.includes(item.status)) return null;
  return rescheduleTarget(item, String(event.over.id), timezoneOf(item.pageId));
}
