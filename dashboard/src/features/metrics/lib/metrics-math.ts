import type { ReelMetrics } from "@/services/types";

export interface SkipPoint {
  title: string;
  skipRate: number;
  [key: string]: string | number;
}

/** Skip rate (in percent) per reel; reels with no skip-rate data are left out, not shown as zero. */
export function skipRatePoints(reels: readonly ReelMetrics[]): SkipPoint[] {
  return reels.flatMap((reel) => {
    const rate = reel.latest?.reelsSkipRate;
    if (rate === null || rate === undefined) return [];
    return [{ title: reel.title, skipRate: Math.round(rate * 1000) / 10 }];
  });
}
