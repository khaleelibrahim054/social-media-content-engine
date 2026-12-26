"use client";

import useSWR from "swr";
import { apiFetcher } from "@/services/api";
import { API_ROUTES } from "@/services/api-routes";
import type { Page } from "@/services/types";

export function usePages() {
  const { data } = useSWR<Page[]>(API_ROUTES.pages, apiFetcher);
  return { pages: data ?? [] };
}
