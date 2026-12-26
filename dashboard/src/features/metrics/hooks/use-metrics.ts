"use client";

import useSWR from "swr";
import { apiFetcher } from "@/services/api";
import { metricsOverviewUrl, metricsReelsUrl } from "@/services/admin-service";
import { LIMITS } from "@/constants/limits";
import type { MetricsOverview, Paged, ReelMetrics } from "@/services/types";

export function useMetrics(pageId: string | null, from: string) {
  const overview = useSWR<MetricsOverview>(metricsOverviewUrl({ page: pageId, from }), apiFetcher);
  const reels = useSWR<Paged<ReelMetrics>>(metricsReelsUrl({ page: pageId, from, limit: LIMITS.pageSizeMax }), apiFetcher);
  return {
    overview: overview.data,
    reels: reels.data?.items ?? [],
    error: overview.error ?? reels.error,
    isLoading: overview.isLoading || reels.isLoading,
  };
}
