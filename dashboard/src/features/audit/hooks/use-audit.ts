"use client";

import useSWR from "swr";
import { parseAsInteger, parseAsString, useQueryStates } from "nuqs";
import { LIMITS } from "@/constants/limits";
import { localInputToIso } from "@/lib/format";
import { apiFetcher } from "@/services/api";
import { auditUrl, type AuditQuery } from "@/services/admin-service";
import type { AuditEntry, Paged, User } from "@/services/types";
import { API_ROUTES } from "@/services/api-routes";

const parsers = {
  action: parseAsString,
  entityType: parseAsString,
  actor: parseAsString,
  from: parseAsString,
  to: parseAsString,
  page: parseAsInteger.withDefault(1),
};

export function useAudit(canPickActor: boolean) {
  const [filters, setFilters] = useQueryStates(parsers);
  const query: AuditQuery = {
    action: filters.action,
    entityType: filters.entityType,
    actorUserId: filters.actor,
    dateFrom: filters.from ? localInputToIso(filters.from) : null,
    dateTo: filters.to ? localInputToIso(filters.to) : null,
  };
  const swr = useSWR<Paged<AuditEntry>>(
    auditUrl({ ...query, limit: LIMITS.pageSize, offset: (filters.page - 1) * LIMITS.pageSize }),
    apiFetcher,
  );
  const users = useSWR<User[]>(canPickActor ? API_ROUTES.users : null, apiFetcher);
  return { filters, setFilters, exportUrl: auditUrl(query, true), users: users.data ?? [], ...swr };
}
