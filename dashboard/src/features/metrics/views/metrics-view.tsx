"use client";

import { parseAsInteger, parseAsString, useQueryState } from "nuqs";
import { ChartWidget } from "@/components/shared/chart-widget";
import { PageFilter } from "@/components/shared/page-filter";
import { PageHeader } from "@/components/shared/page-header";
import { LoadError, Loading } from "@/components/shared/state-notes";
import { usePageOptions } from "@/features/calendar/hooks/use-page-options";
import { Select } from "@/components/ui/select";
import { WEEKDAY_KEYS } from "@/constants/enums";
import { windowOf } from "@/features/overview/lib/overview-math";
import { todayKey } from "@/features/calendar/lib/calendar-math";
import { now } from "@/lib/clock";
import { t } from "@/lib/i18n";
import { MetricTiles } from "../components/metric-tiles";
import { RankedReels } from "../components/ranked-reels";
import { ReelMetricsTable } from "../components/reel-metrics-table";
import { useMetrics } from "../hooks/use-metrics";
import { skipRatePoints } from "../lib/metrics-math";
import { CHART_COLORS } from "@/constants/chart-colors";

const RANGES = [7, 30, 90] as const;

export function MetricsView() {
  const [pageId, setPageId] = useQueryState("page", parseAsString);
  const [rawDays, setDays] = useQueryState("days", parseAsInteger.withDefault(30));
  const days = RANGES.find((r) => r === rawDays) ?? RANGES[1];
  const { pages, timezoneOf } = usePageOptions();
  const zone = timezoneOf(pageId);
  const from = windowOf(todayKey(now(), zone), days, 0, zone).from;
  const { overview, reels, error, isLoading } = useMetrics(pageId, from);
  const best = overview?.bestTime;

  return (
    <>
      <PageHeader title={t("metrics.title")} description={t("metrics.description")} />
      <div className="mb-4 flex flex-wrap items-end gap-3">
        <PageFilter pages={pages} value={pageId} onChange={setPageId} />
        <div className="flex flex-col gap-1">
          <label htmlFor="range" className="text-xs font-medium">{t("metrics.range")}</label>
          <Select id="range" value={days} onChange={(event) => setDays(Number(event.target.value))}>
            {RANGES.map((value) => <option key={value} value={value}>{t("metrics.range.days", { days: value })}</option>)}
          </Select>
        </div>
      </div>
      <LoadError error={error} />
      {isLoading ? <Loading /> : null}
      {overview ? <MetricTiles overview={overview} /> : null}
      {best ? (
        <p className="mb-6 text-sm">
          {t("metrics.best_time", { weekday: t(`weekday.${WEEKDAY_KEYS[best.weekday]}`), hour: String(best.hour).padStart(2, "0"), views: Math.round(best.averageViews) })}
        </p>
      ) : null}
      <div className="mb-6">
        <ChartWidget
          kind="bar"
          title={t("metrics.skip_chart")}
          emptyMessage={t("metrics.skip_chart.empty")}
          data={skipRatePoints(reels)}
          xKey="title"
          series={[{ key: "skipRate", label: t("metrics.skip_rate_percent"), color: CHART_COLORS.danger }]}
        />
      </div>
      <div className="mb-6 grid gap-3 md:grid-cols-2">
        <RankedReels title={t("metrics.top")} reels={overview?.top ?? []} />
        <RankedReels title={t("metrics.bottom")} reels={overview?.bottom ?? []} />
      </div>
      <ReelMetricsTable reels={reels} timezoneOf={timezoneOf} />
    </>
  );
}
