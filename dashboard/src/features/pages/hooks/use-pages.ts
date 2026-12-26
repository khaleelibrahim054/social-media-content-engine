"use client";

import useSWR from "swr";
import { API_ROUTES } from "@/services/api-routes";
import { apiFetcher } from "@/services/api";
import type { Asset, Page, Slot } from "@/services/types";

export const usePages = () => {
  const { data, error, isLoading, mutate } = useSWR<Page[]>(API_ROUTES.pages, apiFetcher);
  return { pages: data ?? [], error, isLoading, refresh: mutate };
};

export const usePage = (id: string) => {
  const { data, error, isLoading, mutate } = useSWR<Page>(API_ROUTES.page(id), apiFetcher);
  return { page: data, error, isLoading, refresh: mutate };
};

export const useSlots = (id: string) => {
  const { data, error, mutate } = useSWR<Slot[]>(API_ROUTES.pageSlots(id), apiFetcher);
  return { slots: data ?? [], error, refresh: mutate };
};

export const useAssets = (id: string) => {
  const { data, error, mutate } = useSWR<Asset[]>(API_ROUTES.pageAssets(id), apiFetcher);
  return { assets: data ?? [], error, refresh: mutate };
};
