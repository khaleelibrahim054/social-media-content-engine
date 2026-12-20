// The only place a URL is written.
const API_PREFIX = "/api/v1";

export const API_ROUTES = {
  health: `${API_PREFIX}/health`,
  authLogin: `${API_PREFIX}/auth/login`,
  me: `${API_PREFIX}/me`,
} as const;
