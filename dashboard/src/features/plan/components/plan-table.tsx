"use client";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Icon } from "@/components/ui/icon";
import { DataTable, type Column } from "@/components/shared/data-table";
import { formatDateTime } from "@/lib/format";
import { t } from "@/lib/i18n";
import type { PlanItem } from "@/services/types";

interface PlanTableProps {
  items: PlanItem[];
  timezone: string;
  canManage: boolean;
  onEdit: (item: PlanItem) => void;
  onDelete: (item: PlanItem) => void;
  onMove: (index: number, direction: -1 | 1) => void;
}

/** Reordering swaps the planned times of neighbours, so both must have one. */
const canSwap = (items: PlanItem[], index: number, direction: -1 | 1): boolean => {
  const other = items[index + direction];
  return !!other && !!items[index].scheduledAt && !!other.scheduledAt && !items[index].used && !other.used;
};

export function PlanTable({ items, timezone, canManage, onEdit, onDelete, onMove }: PlanTableProps) {
  const columns: Column<PlanItem>[] = [
    { key: "title", header: t("plan.title"), cell: (item) => <span className="font-medium">{item.title}</span> },
    { key: "topic", header: t("plan.topic"), cell: (item) => item.topic },
    { key: "length", header: t("plan.length"), cell: (item) => item.lengthSec },
    { key: "when", header: t("plan.scheduled_col"), cell: (item) => (item.scheduledAt ? formatDateTime(item.scheduledAt, timezone) : "—") },
    { key: "source", header: t("plan.source"), cell: (item) => <Badge tone="muted">{t(`enum.plan_item_source.${item.source.toLowerCase()}`)}</Badge> },
    { key: "used", header: t("plan.status"), cell: (item) => (item.used ? <Badge tone="success">{t("plan.used")}</Badge> : <Badge>{t("plan.pending")}</Badge>) },
  ];
  if (canManage) {
    columns.push({
      key: "actions",
      header: t("plan.actions"),
      cell: (item) => {
        const index = items.indexOf(item);
        return (
          <div className="flex gap-1">
            <Button variant="ghost" size="sm" aria-label={t("plan.move_up")} disabled={!canSwap(items, index, -1)} onClick={() => onMove(index, -1)}><Icon name="up" /></Button>
            <Button variant="ghost" size="sm" aria-label={t("plan.move_down")} disabled={!canSwap(items, index, 1)} onClick={() => onMove(index, 1)}><Icon name="down" /></Button>
            <Button variant="ghost" size="sm" aria-label={t("plan.edit")} disabled={item.used} onClick={() => onEdit(item)}><Icon name="edit" /></Button>
            <Button variant="ghost" size="sm" aria-label={t("plan.delete")} disabled={item.used} onClick={() => onDelete(item)}><Icon name="delete" /></Button>
          </div>
        );
      },
    });
  }
  return <DataTable caption={t("plan.title")} columns={columns} rows={items} rowKey={(item) => item.id} emptyMessage={t("plan.empty")} />;
}
