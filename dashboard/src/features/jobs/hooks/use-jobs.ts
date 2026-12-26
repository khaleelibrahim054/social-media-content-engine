"use client";

import useSWR from "swr";
import { parseAsInteger, parseAsString, useQueryStates } from "nuqs";
import { LIMITS } from "@/constants/limits";
import { apiFetcher } from "@/services/api";
import { jobsUrl } from "@/services/admin-service";
import type { Job, Paged } from "@/services/types";

export function useJobs() {
  const [filters, setFilters] = useQueryStates({
    status: parseAsString,
    type: parseAsString,
    page: parseAsInteger.withDefault(1),
  });
  const url = jobsUrl({
    status: filters.status,
    type: filters.type,
    limit: LIMITS.pageSize,
    offset: (filters.page - 1) * LIMITS.pageSize,
  });
  const swr = useSWR<Paged<Job>>(url, apiFetcher);
  return { filters, setFilters, ...swr };
}
