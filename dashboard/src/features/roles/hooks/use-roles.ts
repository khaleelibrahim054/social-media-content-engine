"use client";

import useSWR from "swr";
import { API_ROUTES } from "@/services/api-routes";
import { apiFetcher } from "@/services/api";
import type { PermissionInfo, Role } from "@/services/types";

export const useRoles = () => useSWR<Role[]>(API_ROUTES.roles, apiFetcher);
export const usePermissionCatalogue = () => useSWR<PermissionInfo[]>(API_ROUTES.permissions, apiFetcher);
