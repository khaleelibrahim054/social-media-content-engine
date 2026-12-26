import { DataTable, type Column } from "@/components/shared/data-table";
import { formatDateTime, formatNumber, formatPercent } from "@/lib/format";
import { t } from "@/lib/i18n";
import type { ReelMetrics, Snapshot } from "@/services/types";

export function ReelMetricsView({ metrics, timezone }: { metrics: ReelMetrics; timezone: string }) {
  const columns: Column<Snapshot>[] = [
    { key: "at", header: t("reels.metrics.taken_at"), cell: (s) => formatDateTime(s.takenAt, timezone) },
    { key: "views", header: t("reels.metrics.views"), cell: (s) => formatNumber(s.views) },
    { key: "reach", header: t("reels.metrics.reach"), cell: (s) => formatNumber(s.reach) },
    { key: "likes", header: t("reels.metrics.likes"), cell: (s) => formatNumber(s.likes) },
    { key: "comments", header: t("reels.metrics.comments"), cell: (s) => formatNumber(s.comments) },
    { key: "shares", header: t("reels.metrics.shares"), cell: (s) => formatNumber(s.shares) },
    { key: "saved", header: t("reels.metrics.saved"), cell: (s) => formatNumber(s.saved) },
    { key: "skip", header: t("reels.metrics.skip_rate"), cell: (s) => formatPercent(s.reelsSkipRate) },
  ];
  return (
    <div className="flex flex-col gap-2">
      <p className="text-sm">{t("reels.metrics.engagement")}: <strong>{formatPercent(metrics.engagementRate)}</strong></p>
      <DataTable columns={columns} rows={metrics.series} rowKey={(s) => s.takenAt} emptyMessage={t("reels.metrics.empty")} caption={t("reels.metrics.title")} />
    </div>
  );
}
