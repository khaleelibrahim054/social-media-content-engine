import { API_ROUTES, withQuery } from "./api-routes";
import { apiClient } from "./api";
import type {
  AuditEntry, IntegrationHealth, Job, Me, MetricsOverview, Paged, PermissionInfo, ReelMetrics, ResetLink, Role,
  RuntimeSettings, User,
} from "./types";

export const getMe = () => apiClient<Me>(API_ROUTES.me);
export const logout = () => apiClient<{ ok: boolean }>(API_ROUTES.authLogout, { method: "POST" });
export const requestReset = (email: string) => apiClient<{ ok: boolean }>(API_ROUTES.authResetRequest, { method: "POST", body: { email } });
export const resetPassword = (token: string, password: string) =>
  apiClient<{ ok: boolean }>(API_ROUTES.authReset, { method: "POST", body: { token, password } });
export const createTelegramLink = () => apiClient<{ code: string; expiresAt: string }>(API_ROUTES.meTelegramLink, { method: "POST" });

export const listUsers = () => apiClient<User[]>(API_ROUTES.users);
export const inviteUser = (body: { email: string; name: string; roleIds: string[] }) => apiClient<ResetLink>(API_ROUTES.users, { method: "POST", body });
export const updateUser = (id: string, body: { name?: string; roleIds?: string[] }) => apiClient<User>(API_ROUTES.user(id), { method: "PATCH", body });
export const disableUser = (id: string, reason: string | null) => apiClient<User>(API_ROUTES.userDisable(id), { method: "POST", body: { reason } });
export const enableUser = (id: string) => apiClient<User>(API_ROUTES.userEnable(id), { method: "POST" });
export const userResetLink = (id: string) => apiClient<ResetLink>(API_ROUTES.userResetLink(id), { method: "POST" });

export const listRoles = () => apiClient<Role[]>(API_ROUTES.roles);
export const listPermissions = () => apiClient<PermissionInfo[]>(API_ROUTES.permissions);
export const createRole = (body: { name: string; description: string; permissions: string[] }) => apiClient<Role>(API_ROUTES.roles, { method: "POST", body });
export const updateRole = (id: string, body: { name: string; description: string; permissions: string[] }) =>
  apiClient<Role>(API_ROUTES.role(id), { method: "PATCH", body });
export const deleteRole = (id: string) => apiClient<{ ok: boolean }>(API_ROUTES.role(id), { method: "DELETE" });

export interface AuditQuery {
  action?: string | null; actorUserId?: string | null; entityType?: string | null; entityId?: string | null;
  dateFrom?: string | null; dateTo?: string | null; limit?: number; offset?: number;
}
export const auditUrl = (q: AuditQuery, exportCsv = false) =>
  withQuery(exportCsv ? API_ROUTES.auditExport : API_ROUTES.audit, { ...q });
export const listAudit = (q: AuditQuery) => apiClient<Paged<AuditEntry>>(auditUrl(q));

export interface JobQuery { status?: string | null; type?: string | null; limit?: number; offset?: number }
export const jobsUrl = (q: JobQuery) => withQuery(API_ROUTES.jobs, { ...q });
export const listJobs = (q: JobQuery) => apiClient<Paged<Job>>(jobsUrl(q));
export const retryJob = (id: string) => apiClient<Job>(API_ROUTES.jobRetry(id), { method: "POST" });

export const getSettings = () => apiClient<RuntimeSettings>(API_ROUTES.settings);
export const updateSettings = (body: Partial<RuntimeSettings>) => apiClient<RuntimeSettings>(API_ROUTES.settings, { method: "PATCH", body });
export const getIntegrationHealth = () => apiClient<IntegrationHealth[]>(API_ROUTES.healthIntegrations);

export interface MetricsQuery { page?: string | null; from?: string | null; to?: string | null; limit?: number; offset?: number }
export const metricsOverviewUrl = (q: MetricsQuery) => withQuery(API_ROUTES.metricsOverview, { ...q });
export const metricsReelsUrl = (q: MetricsQuery) => withQuery(API_ROUTES.metricsReels, { ...q });
export const getMetricsOverview = (q: MetricsQuery) => apiClient<MetricsOverview>(metricsOverviewUrl(q));
export const listReelMetrics = (q: MetricsQuery) => apiClient<Paged<ReelMetrics>>(metricsReelsUrl(q));
