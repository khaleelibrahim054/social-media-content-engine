"use client";

import useSWR from "swr";
import { reelsUrl } from "@/services/reels-service";
import { apiFetcher } from "@/services/api";
import { LIMITS } from "@/constants/limits";
import type { Paged, Reel, ReelDetail } from "@/services/types";
import { API_ROUTES } from "@/services/api-routes";

export function useApprovalQueue(pageId: string | null) {
  const key = reelsUrl({ status: "AWAITING_APPROVAL", pageId, limit: LIMITS.pageSizeMax });
  return useSWR<Paged<Reel>>(key, apiFetcher);
}

export function useQueueDetail(reelId: string) {
  return useSWR<ReelDetail>(API_ROUTES.reel(reelId), apiFetcher);
}
