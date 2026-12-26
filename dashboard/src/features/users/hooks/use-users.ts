"use client";

import useSWR from "swr";
import { API_ROUTES } from "@/services/api-routes";
import { apiFetcher } from "@/services/api";
import type { Role, User } from "@/services/types";

export function useUsers() {
  return useSWR<User[]>(API_ROUTES.users, apiFetcher);
}

export function useRoleOptions() {
  return useSWR<Role[]>(API_ROUTES.roles, apiFetcher);
}
