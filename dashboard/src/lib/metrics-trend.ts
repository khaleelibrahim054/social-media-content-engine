import { formatInTimeZone } from "date-fns-tz";
import type { ReelMetrics } from "@/services/types";

export interface TrendPoint {
  day: string;
  views: number;
  reach: number;
  [key: string]: string | number;
}

const dayKey = (iso: string, timezone: string) => formatInTimeZone(new Date(iso), timezone, "yyyy-MM-dd");

/**
 * Snapshots are cumulative per reel, so a day's total is the sum over reels of the last snapshot
 * taken on or before that day (reels not yet published that day count as zero).
 */
export function buildTrend(reels: readonly ReelMetrics[], days: readonly string[], timezone: string): TrendPoint[] {
  return days.map((day) => {
    let views = 0;
    let reach = 0;
    for (const reel of reels) {
      const upTo = reel.series.filter((s) => dayKey(s.takenAt, timezone) <= day);
      const last = upTo.at(-1);
      if (!last) continue;
      views += last.views;
      reach += last.reach;
    }
    return { day, views, reach };
  });
}
