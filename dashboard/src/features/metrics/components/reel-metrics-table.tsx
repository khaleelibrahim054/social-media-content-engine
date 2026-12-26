import Link from "next/link";
import { DataTable, type Column } from "@/components/shared/data-table";
import { ROUTES } from "@/constants/routes";
import { formatDate, formatNumber, formatPercent } from "@/lib/format";
import { t } from "@/lib/i18n";
import type { ReelMetrics } from "@/services/types";

interface ReelMetricsTableProps {
  reels: readonly ReelMetrics[];
  timezoneOf: (pageId: string) => string;
}

export function ReelMetricsTable({ reels, timezoneOf }: ReelMetricsTableProps) {
  const columns: Column<ReelMetrics>[] = [
    { key: "title", header: t("metrics.col.reel"), cell: (r) => <Link className="underline" href={ROUTES.reel(r.reelId)}>{r.title}</Link> },
    { key: "published", header: t("metrics.col.published"), cell: (r) => formatDate(r.publishedAt, timezoneOf(r.pageId)) },
    { key: "views", header: t("metrics.views"), cell: (r) => formatNumber(r.latest?.views ?? 0), className: "text-right" },
    { key: "reach", header: t("metrics.reach"), cell: (r) => formatNumber(r.latest?.reach ?? 0), className: "text-right" },
    { key: "engagement", header: t("metrics.engagement"), cell: (r) => formatPercent(r.engagementRate), className: "text-right" },
    { key: "skip", header: t("metrics.skip_rate"), cell: (r) => formatPercent(r.latest?.reelsSkipRate ?? null), className: "text-right" },
  ];
  return (
    <DataTable columns={columns} rows={reels} rowKey={(r) => r.reelId} emptyMessage={t("metrics.empty")} caption={t("metrics.table")} />
  );
}
