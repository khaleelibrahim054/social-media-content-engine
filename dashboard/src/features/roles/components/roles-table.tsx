import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { DataTable, type Column } from "@/components/shared/data-table";
import { t } from "@/lib/i18n";
import type { Role } from "@/services/types";
import { permissionLabel } from "./permission-checklist";

export const OWNER_ROLE_KEY = "owner";
export const isOwnerRole = (role: Role): boolean => role.systemKey === OWNER_ROLE_KEY;
/** A role can be deleted only when it is not a system role and nobody holds it. */
export const canDeleteRole = (role: Role): boolean => role.systemKey === null && role.userCount === 0;

interface RolesTableProps {
  roles: Role[];
  onEdit: (role: Role) => void;
  onDelete: (role: Role) => void;
}

export function RolesTable({ roles, onEdit, onDelete }: RolesTableProps) {
  const columns: Column<Role>[] = [
    {
      key: "name",
      header: t("roles.name"),
      cell: (r) => (
        <>
          {r.name} {r.systemKey ? <Badge tone="muted">{t("roles.system")}</Badge> : null}
        </>
      ),
    },
    { key: "description", header: t("roles.description"), className: "max-w-xs whitespace-normal", cell: (r) => r.description || "—" },
    { key: "users", header: t("roles.users"), cell: (r) => r.userCount },
    {
      key: "permissions",
      header: t("roles.permissions"),
      className: "max-w-sm whitespace-normal",
      cell: (r) => (isOwnerRole(r) ? t("roles.all_permissions") : r.permissions.map(permissionLabel).join(", ") || "—"),
    },
    {
      key: "actions",
      header: t("common.actions"),
      cell: (r) => (
        <div className="flex gap-1">
          <Button size="sm" variant="outline" disabled={isOwnerRole(r)} onClick={() => onEdit(r)}>{t("common.edit")}</Button>
          <Button size="sm" variant="outline" disabled={!canDeleteRole(r)} title={canDeleteRole(r) ? undefined : t("roles.delete_blocked")} onClick={() => onDelete(r)}>
            {t("common.delete")}
          </Button>
        </div>
      ),
    },
  ];
  return <DataTable columns={columns} rows={roles} rowKey={(r) => r.id} emptyMessage={t("roles.empty")} caption={t("roles.title")} />;
}
