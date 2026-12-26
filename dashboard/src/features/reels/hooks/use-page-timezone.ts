"use client";

import useSWR from "swr";
import { DEFAULT_TIMEZONE } from "@/lib/format";
import { apiFetcher } from "@/services/api";
import { API_ROUTES } from "@/services/api-routes";
import type { Page } from "@/services/types";

export function usePageTimezone(pageId: string | undefined): string {
  const { data } = useSWR<Page[]>(pageId ? API_ROUTES.pages : null, apiFetcher);
  return data?.find((p) => p.id === pageId)?.timezone ?? DEFAULT_TIMEZONE;
}
