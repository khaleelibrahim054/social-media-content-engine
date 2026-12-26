import { StatTile } from "@/features/overview/components/stat-tile";
import { formatNumber, formatPercent } from "@/lib/format";
import { t } from "@/lib/i18n";
import type { MetricsOverview } from "@/services/types";

export function MetricTiles({ overview }: { overview: MetricsOverview }) {
  return (
    <div className="mb-6 grid grid-cols-2 gap-3 lg:grid-cols-4">
      <StatTile label={t("metrics.reels")} value={formatNumber(overview.reels)} />
      <StatTile label={t("metrics.views")} value={formatNumber(overview.views)} />
      <StatTile label={t("metrics.reach")} value={formatNumber(overview.reach)} />
      <StatTile label={t("metrics.engagement")} value={formatPercent(overview.engagementRate)} />
      <StatTile label={t("metrics.skip_rate")} value={formatPercent(overview.skipRate)} />
      <StatTile label={t("metrics.likes")} value={formatNumber(overview.likes)} />
      <StatTile label={t("metrics.shares")} value={formatNumber(overview.shares)} />
      <StatTile label={t("metrics.saved")} value={formatNumber(overview.saved)} />
    </div>
  );
}
