"use client";

import useSWR from "swr";
import { apiFetcher } from "@/services/api";
import { API_ROUTES } from "@/services/api-routes";
import type { MediaUrls } from "@/services/types";

/** Signed media URLs of one reel version, fetched fresh per version. */
export function useReelMedia(reelId: string, version: number) {
  return useSWR<MediaUrls>(API_ROUTES.reelMedia(reelId, version), apiFetcher, { revalidateOnFocus: false });
}
