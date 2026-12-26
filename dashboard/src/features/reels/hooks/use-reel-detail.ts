"use client";

import useSWR from "swr";
import { apiFetcher } from "@/services/api";
import { API_ROUTES } from "@/services/api-routes";
import { metricsReelsUrl } from "@/services/admin-service";
import { LIMITS } from "@/constants/limits";
import type { Paged, ReelDetail, ReelMetrics } from "@/services/types";

export function useReelDetail(reelId: string) {
  return useSWR<ReelDetail>(API_ROUTES.reel(reelId), apiFetcher);
}

/** The metrics row of one reel (the API lists per page; we pick ours). */
export function useReelMetrics(pageId: string | undefined, reelId: string, enabled: boolean) {
  const key = pageId && enabled ? metricsReelsUrl({ page: pageId, limit: LIMITS.pageSizeMax }) : null;
  const { data } = useSWR<Paged<ReelMetrics>>(key, apiFetcher);
  return data?.items.find((item) => item.reelId === reelId) ?? null;
}
