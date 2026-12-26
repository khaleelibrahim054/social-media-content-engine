import type { IconName } from "@/components/ui/icon";
import { PERMISSIONS, type Permission } from "./permissions";
import { ROUTES } from "./routes";

export interface MenuItem {
  key: string;
  labelKey: string;
  href: string;
  icon: IconName;
  permission: Permission | null;
}

/** The one dashboard menu. Items the signed-in user lacks the permission for are hidden. */
export const MENU: readonly MenuItem[] = [
  { key: "overview", labelKey: "menu.overview", href: ROUTES.overview, icon: "overview", permission: PERMISSIONS.reelsView },
  { key: "calendar", labelKey: "menu.calendar", href: ROUTES.calendar, icon: "calendar", permission: PERMISSIONS.reelsView },
  { key: "approvals", labelKey: "menu.approvals", href: ROUTES.approvals, icon: "approvals", permission: PERMISSIONS.reelsView },
  { key: "pages", labelKey: "menu.pages", href: ROUTES.pages, icon: "pages", permission: PERMISSIONS.pagesView },
  { key: "plan", labelKey: "menu.plan", href: ROUTES.plan, icon: "plan", permission: PERMISSIONS.pagesView },
  { key: "metrics", labelKey: "menu.metrics", href: ROUTES.metrics, icon: "metrics", permission: PERMISSIONS.metricsView },
  { key: "jobs", labelKey: "menu.jobs", href: ROUTES.jobs, icon: "jobs", permission: PERMISSIONS.settingsManage },
  { key: "users", labelKey: "menu.users", href: ROUTES.users, icon: "users", permission: PERMISSIONS.usersManage },
  { key: "roles", labelKey: "menu.roles", href: ROUTES.roles, icon: "roles", permission: PERMISSIONS.rolesManage },
  { key: "audit", labelKey: "menu.audit", href: ROUTES.audit, icon: "audit", permission: PERMISSIONS.auditView },
  { key: "settings", labelKey: "menu.settings", href: ROUTES.settings, icon: "settings", permission: PERMISSIONS.settingsManage },
  { key: "profile", labelKey: "menu.profile", href: ROUTES.profile, icon: "profile", permission: null },
];
