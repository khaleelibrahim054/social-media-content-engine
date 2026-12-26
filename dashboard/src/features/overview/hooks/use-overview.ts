"use client";

import useSWR from "swr";
import { apiFetcher } from "@/services/api";
import { metricsReelsUrl } from "@/services/admin-service";
import { calendarUrl, reelsUrl } from "@/services/reels-service";
import { LIMITS } from "@/constants/limits";
import type { CalendarItem, Paged, Reel, ReelMetrics } from "@/services/types";

interface OverviewWindow {
  upcomingFrom: string;
  upcomingTo: string;
  trendFrom: string;
}

export function useOverview(window: OverviewWindow, canMetrics: boolean) {
  const upcoming = useSWR<CalendarItem[]>(calendarUrl(window.upcomingFrom, window.upcomingTo), apiFetcher);
  const awaiting = useSWR<Paged<Reel>>(reelsUrl({ status: "AWAITING_APPROVAL", limit: 1 }), apiFetcher);
  const failed = useSWR<Paged<Reel>>(reelsUrl({ status: "FAILED", limit: 1 }), apiFetcher);
  const trend = useSWR<Paged<ReelMetrics>>(
    canMetrics ? metricsReelsUrl({ from: window.trendFrom, limit: LIMITS.pageSizeMax }) : null,
    apiFetcher,
  );
  return {
    upcoming: upcoming.data ?? [],
    awaiting: awaiting.data?.total ?? 0,
    failed: failed.data?.total ?? 0,
    trendReels: trend.data?.items ?? [],
    error: upcoming.error ?? awaiting.error ?? failed.error ?? trend.error,
    isLoading: upcoming.isLoading || awaiting.isLoading || failed.isLoading,
  };
}
