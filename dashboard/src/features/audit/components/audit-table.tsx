import { DataTable, type Column } from "@/components/shared/data-table";
import { formatDateTime } from "@/lib/format";
import { t } from "@/lib/i18n";
import type { AuditEntry } from "@/services/types";

const hasData = (entry: AuditEntry): boolean => Object.keys(entry.data).length > 0;

export function AuditTable({ entries }: { entries: AuditEntry[] }) {
  const columns: Column<AuditEntry>[] = [
    { key: "at", header: t("audit.col.when"), cell: (e) => formatDateTime(e.createdAt) },
    { key: "actor", header: t("audit.col.actor"), cell: (e) => e.actorName ?? e.actorKind },
    { key: "action", header: t("audit.col.action"), cell: (e) => e.action },
    { key: "entity", header: t("audit.col.entity"), cell: (e) => (e.entityType ? `${e.entityType}` : "—") },
    { key: "reason", header: t("audit.col.reason"), className: "max-w-xs whitespace-normal", cell: (e) => e.reason ?? "—" },
    {
      key: "data",
      header: t("audit.col.data"),
      className: "max-w-sm whitespace-normal",
      cell: (e) =>
        hasData(e) ? (
          <details>
            <summary className="cursor-pointer underline">{t("audit.show_data")}</summary>
            <pre className="mt-1 max-w-xs overflow-x-auto rounded bg-black/5 p-2 text-xs">{JSON.stringify(e.data, null, 2)}</pre>
          </details>
        ) : (
          "—"
        ),
    },
  ];
  return <DataTable columns={columns} rows={entries} rowKey={(e) => e.id} emptyMessage={t("audit.empty")} caption={t("audit.title")} />;
}
