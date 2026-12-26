"use client";

import useSWR from "swr";
import { API_ROUTES } from "@/services/api-routes";
import { apiFetcher } from "@/services/api";
import type { PlanItem } from "@/services/types";

export const usePlanItems = (pageId: string | null) => {
  const { data, error, isLoading, mutate } = useSWR<PlanItem[]>(pageId ? API_ROUTES.pagePlan(pageId) : null, apiFetcher);
  return { items: data ?? [], error, isLoading, refresh: mutate };
};
