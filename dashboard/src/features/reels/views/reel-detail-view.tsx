"use client";

import { useQueryState } from "nuqs";
import { PageHeader } from "@/components/shared/page-header";
import { Loading, LoadError } from "@/components/shared/state-notes";
import { Select } from "@/components/ui/select";
import { useMe } from "@/features/auth/hooks/use-me";
import { PERMISSIONS } from "@/constants/permissions";
import { t } from "@/lib/i18n";
import { FeedbackThread } from "../components/feedback-thread";
import { ReelActions } from "../components/reel-actions";
import { ReelMetricsView } from "../components/reel-metrics";
import { ReelSummary } from "../components/reel-summary";
import { ScriptDiffView } from "../components/script-diff-view";
import { StatusTimeline } from "../components/status-timeline";
import { VersionCard } from "../components/version-card";
import { usePageTimezone } from "../hooks/use-page-timezone";
import { useReelDetail, useReelMetrics } from "../hooks/use-reel-detail";

const Section = ({ title, children }: { title: string; children: React.ReactNode }) => (
  <section className="mt-6"><h2 className="mb-2 text-lg font-semibold">{title}</h2>{children}</section>
);

export function ReelDetailView({ reelId }: { reelId: string }) {
  const { data, error, mutate } = useReelDetail(reelId);
  const { can } = useMe();
  const timezone = usePageTimezone(data?.reel.pageId);
  const [compareRaw, setCompare] = useQueryState("compare");
  const metrics = useReelMetrics(data?.reel.pageId, reelId, !!data?.reel.publishedAt && can(PERMISSIONS.metricsView));

  if (error) return <LoadError error={error} />;
  if (!data) return <Loading />;
  const { reel, versions } = data;
  const sorted = [...versions].sort((a, b) => b.version - a.version);
  const compareWith = sorted.find((v) => String(v.version) === compareRaw) ?? sorted[1];
  const latest = sorted[0];

  return (
    <>
      <PageHeader title={reel.title} actions={<ReelActions reel={reel} timezone={timezone} onDone={() => mutate()} />} />
      <ReelSummary reel={reel} timezone={timezone} />
      <Section title={t("reels.versions")}>
        <div className="grid gap-4 md:grid-cols-2">
          {[latest, compareWith].filter((v) => v !== undefined).map((v) => (
            <VersionCard key={v.version} reelId={reel.id} version={v} current={v.version === reel.currentVersion} approved={v.version === reel.approvedVersion} timezone={timezone} />
          ))}
        </div>
      </Section>
      {latest && compareWith && latest !== compareWith && (
        <Section title={t("reels.diff.title")}>
          <label htmlFor="compare" className="mb-2 block text-sm">{t("reels.diff.compare", { n: latest.version })}</label>
          <Select id="compare" className="mb-3 max-w-xs" value={String(compareWith.version)} onChange={(e) => setCompare(e.target.value)}>
            {sorted.slice(1).map((v) => <option key={v.version} value={v.version}>{t("reels.version_n", { n: v.version })}</option>)}
          </Select>
          <ScriptDiffView before={compareWith} after={latest} />
        </Section>
      )}
      <Section title={t("reels.feedback.title")}><FeedbackThread feedback={data.feedback} timezone={timezone} /></Section>
      <Section title={t("reels.timeline.title")}><StatusTimeline entries={data.timeline} timezone={timezone} /></Section>
      {metrics && <Section title={t("reels.metrics.title")}><ReelMetricsView metrics={metrics} timezone={timezone} /></Section>}
    </>
  );
}
