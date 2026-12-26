import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { DataTable, type Column } from "@/components/shared/data-table";
import { USER_STATUS_LABELS } from "@/constants/enums";
import { formatDateTime } from "@/lib/format";
import { t } from "@/lib/i18n";
import type { User } from "@/services/types";

export type UserAction = "edit" | "disable" | "enable" | "reset";

interface UsersTableProps {
  users: User[];
  onAction: (action: UserAction, user: User) => void;
}

export function UsersTable({ users, onAction }: UsersTableProps) {
  const columns: Column<User>[] = [
    { key: "name", header: t("users.name"), cell: (u) => u.name },
    { key: "email", header: t("auth.email"), cell: (u) => u.email },
    { key: "roles", header: t("users.roles"), cell: (u) => u.roles.map((r) => r.name).join(", ") || "—" },
    {
      key: "status",
      header: t("users.status"),
      cell: (u) => <Badge tone={u.status === "Active" ? "success" : u.status === "Disabled" ? "muted" : "warning"}>{t(USER_STATUS_LABELS[u.status])}</Badge>,
    },
    { key: "telegram", header: t("users.telegram"), cell: (u) => (u.telegramLinked ? t("common.yes") : t("common.no")) },
    { key: "created", header: t("users.created"), cell: (u) => formatDateTime(u.createdAt) },
    {
      key: "actions",
      header: t("common.actions"),
      cell: (u) => (
        <div className="flex gap-1">
          <Button size="sm" variant="outline" onClick={() => onAction("edit", u)}>{t("common.edit")}</Button>
          {u.status === "Disabled" ? (
            <Button size="sm" variant="outline" onClick={() => onAction("enable", u)}>{t("users.enable")}</Button>
          ) : (
            <Button size="sm" variant="outline" onClick={() => onAction("disable", u)}>{t("users.disable")}</Button>
          )}
          <Button size="sm" variant="outline" onClick={() => onAction("reset", u)}>{t("users.reset_link")}</Button>
        </div>
      ),
    },
  ];
  return <DataTable columns={columns} rows={users} rowKey={(u) => u.id} emptyMessage={t("users.empty")} caption={t("users.title")} />;
}
