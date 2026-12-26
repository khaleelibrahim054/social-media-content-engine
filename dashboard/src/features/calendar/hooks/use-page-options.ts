"use client";

import useSWR from "swr";
import { API_ROUTES } from "@/services/api-routes";
import { apiFetcher } from "@/services/api";
import { DEFAULT_TIMEZONE } from "@/lib/format";
import type { Page } from "@/services/types";

/** The pages the user may see, for filters; `timezoneOf` falls back to the default for "all pages". */
export function usePageOptions() {
  const { data, error, isLoading } = useSWR<Page[]>(API_ROUTES.pages, apiFetcher);
  const pages = data ?? [];
  const timezoneOf = (pageId: string | null | undefined): string =>
    pages.find((page) => page.id === pageId)?.timezone ?? DEFAULT_TIMEZONE;
  return { pages, error, isLoading, timezoneOf };
}
