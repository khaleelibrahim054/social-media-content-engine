"use client";

import useSWR from "swr";
import { API_ROUTES } from "@/services/api-routes";
import { apiFetcher } from "@/services/api";
import type { IntegrationHealth, RuntimeSettings } from "@/services/types";

export const useRuntimeSettings = () => useSWR<RuntimeSettings>(API_ROUTES.settings, apiFetcher);
export const useIntegrationHealth = () => useSWR<IntegrationHealth[]>(API_ROUTES.healthIntegrations, apiFetcher);
