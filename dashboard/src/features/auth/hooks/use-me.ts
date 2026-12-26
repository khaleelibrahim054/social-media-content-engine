"use client";

import { useEffect } from "react";
import useSWR from "swr";
import { API_ROUTES } from "@/services/api-routes";
import { apiFetcher, setCsrfToken } from "@/services/api";
import type { Me } from "@/services/types";

export function useMe() {
  const { data, error, isLoading, mutate } = useSWR<Me>(API_ROUTES.me, apiFetcher, {
    onSuccess: (me) => setCsrfToken(me.csrfToken),
    shouldRetryOnError: false,
    revalidateOnFocus: false,
  });
  useEffect(() => {
    if (data) setCsrfToken(data.csrfToken);
  }, [data]);
  const permissions = data?.permissions ?? [];
  return {
    me: data,
    error,
    isLoading,
    refresh: mutate,
    can: (permission: string | null) => permission === null || permissions.includes(permission),
  };
}
