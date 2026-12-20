import { API_ROUTES } from "./api-routes";
import { apiClient } from "./api";

export interface LoginInput {
  email: string;
  password: string;
}

export const login = (input: LoginInput) => apiClient<{ csrfToken?: string }>(API_ROUTES.authLogin, { method: "POST", body: input });
