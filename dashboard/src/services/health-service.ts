import { API_ROUTES } from "./api-routes";
import { apiClient } from "./api";

export const getHealth = () => apiClient<{ status: string }>(API_ROUTES.health);
