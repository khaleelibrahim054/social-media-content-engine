// The only place a URL is written.
const API_PREFIX = "/api/v1";
const p = (path: string) => `${API_PREFIX}${path}`;
const enc = encodeURIComponent;

export const API_ROUTES = {
  health: p("/health"),
  healthIntegrations: p("/health/integrations"),
  authLogin: p("/auth/login"),
  authLogout: p("/auth/logout"),
  authResetRequest: p("/auth/password/reset-request"),
  authReset: p("/auth/password/reset"),
  me: p("/me"),
  meTelegramLink: p("/me/telegram-link"),
  users: p("/users"),
  user: (id: string) => p(`/users/${enc(id)}`),
  userDisable: (id: string) => p(`/users/${enc(id)}/disable`),
  userEnable: (id: string) => p(`/users/${enc(id)}/enable`),
  userResetLink: (id: string) => p(`/users/${enc(id)}/reset-link`),
  roles: p("/roles"),
  role: (id: string) => p(`/roles/${enc(id)}`),
  permissions: p("/permissions"),
  audit: p("/audit"),
  auditExport: p("/audit/export"),
  pages: p("/pages"),
  page: (id: string) => p(`/pages/${enc(id)}`),
  pageAssets: (id: string) => p(`/pages/${enc(id)}/assets`),
  pageAsset: (id: string, name: string) => p(`/pages/${enc(id)}/assets/${enc(name)}`),
  pageSlots: (id: string) => p(`/pages/${enc(id)}/slots`),
  pageSlot: (id: string, slotId: string) => p(`/pages/${enc(id)}/slots/${enc(slotId)}`),
  pageTestInstagram: (id: string) => p(`/pages/${enc(id)}/test-instagram`),
  pageTestTelegram: (id: string) => p(`/pages/${enc(id)}/test-telegram`),
  pagePlan: (id: string) => p(`/pages/${enc(id)}/plan`),
  pagePlanGenerate: (id: string) => p(`/pages/${enc(id)}/plan/generate`),
  planItem: (id: string) => p(`/plan-items/${enc(id)}`),
  reels: p("/reels"),
  reel: (id: string) => p(`/reels/${enc(id)}`),
  reelApprove: (id: string) => p(`/reels/${enc(id)}/approve`),
  reelComment: (id: string) => p(`/reels/${enc(id)}/comment`),
  reelReschedule: (id: string) => p(`/reels/${enc(id)}/reschedule`),
  reelDrop: (id: string) => p(`/reels/${enc(id)}/drop`),
  reelRetry: (id: string) => p(`/reels/${enc(id)}/retry`),
  reelRegenerate: (id: string) => p(`/reels/${enc(id)}/regenerate`),
  reelMedia: (id: string, version: number) => p(`/reels/${enc(id)}/versions/${version}/media`),
  calendar: p("/calendar"),
  jobs: p("/jobs"),
  jobRetry: (id: string) => p(`/jobs/${enc(id)}/retry`),
  settings: p("/settings"),
  metricsOverview: p("/metrics/overview"),
  metricsReels: p("/metrics/reels"),
} as const;

export type QueryParams = Record<string, string | number | boolean | null | undefined>;

/** Appends the defined params as a query string. */
export const withQuery = (path: string, params: QueryParams = {}): string => {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null || value === "") continue;
    search.set(key, String(value));
  }
  const text = search.toString();
  return text ? `${path}?${text}` : path;
};
