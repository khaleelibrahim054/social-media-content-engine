"use client";

import { ChartWidget } from "@/components/shared/chart-widget";
import { PageHeader } from "@/components/shared/page-header";
import { LoadError, Loading } from "@/components/shared/state-notes";
import { usePageOptions } from "@/features/calendar/hooks/use-page-options";
import { useMe } from "@/features/auth/hooks/use-me";
import { PERMISSIONS } from "@/constants/permissions";
import { ROUTES } from "@/constants/routes";
import { todayKey } from "@/features/calendar/lib/calendar-math";
import { now } from "@/lib/clock";
import { DEFAULT_TIMEZONE, formatNumber } from "@/lib/format";
import { t } from "@/lib/i18n";
import { buildTrend } from "@/lib/metrics-trend";
import { StatTile } from "../components/stat-tile";
import { UpcomingList } from "../components/upcoming-list";
import { useOverview } from "../hooks/use-overview";
import { windowOf } from "../lib/overview-math";
import { CHART_COLORS } from "@/constants/chart-colors";

const UPCOMING_DAYS = 7;
const TREND_DAYS = 30;

export function OverviewView() {
  const { can } = useMe();
  const { timezoneOf } = usePageOptions();
  const today = todayKey(now(), DEFAULT_TIMEZONE);
  const upcomingWindow = windowOf(today, 0, UPCOMING_DAYS, DEFAULT_TIMEZONE);
  const trendWindow = windowOf(today, TREND_DAYS, 0, DEFAULT_TIMEZONE);
  const canMetrics = can(PERMISSIONS.metricsView);
  const overview = useOverview(
    { upcomingFrom: upcomingWindow.from, upcomingTo: upcomingWindow.to, trendFrom: trendWindow.from },
    canMetrics,
  );
  const trend = buildTrend(overview.trendReels, trendWindow.days, DEFAULT_TIMEZONE);

  return (
    <>
      <PageHeader title={t("overview.title")} description={t("overview.description")} />
      <LoadError error={overview.error} />
      {overview.isLoading ? <Loading /> : null}
      <div className="mb-6 grid grid-cols-1 gap-3 sm:grid-cols-2">
        <StatTile label={t("overview.awaiting")} value={formatNumber(overview.awaiting)} href={ROUTES.approvals} />
        <StatTile label={t("overview.failures")} value={formatNumber(overview.failed)} />
      </div>
      <h2 className="mb-2 text-lg font-semibold">{t("overview.upcoming")}</h2>
      <UpcomingList items={overview.upcoming} timezoneOf={timezoneOf} />
      {canMetrics ? (
        <section className="mt-6">
          <h2 className="mb-2 text-lg font-semibold">{t("overview.trend")}</h2>
          <ChartWidget
            kind="line"
            title={t("overview.trend.chart")}
            emptyMessage={t("overview.trend.empty")}
            data={overview.trendReels.length ? trend : []}
            xKey="day"
            series={[
              { key: "views", label: t("metrics.views"), color: CHART_COLORS.views },
              { key: "reach", label: t("metrics.reach"), color: CHART_COLORS.reach },
            ]}
          />
        </section>
      ) : null}
    </>
  );
}
