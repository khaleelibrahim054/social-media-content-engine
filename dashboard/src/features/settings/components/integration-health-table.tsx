import { Badge } from "@/components/ui/badge";
import { DataTable, type Column } from "@/components/shared/data-table";
import { t } from "@/lib/i18n";
import type { IntegrationHealth } from "@/services/types";

export function IntegrationHealthTable({ items }: { items: IntegrationHealth[] }) {
  const columns: Column<IntegrationHealth>[] = [
    { key: "name", header: t("settings.integration.name"), cell: (i) => i.name },
    { key: "mode", header: t("settings.integration.mode"), cell: (i) => <Badge tone={i.mode === "Live" ? "success" : "muted"}>{i.mode}</Badge> },
  ];
  return <DataTable columns={columns} rows={items} rowKey={(i) => i.name} emptyMessage={t("settings.integration.empty")} caption={t("settings.integration.title")} />;
}
