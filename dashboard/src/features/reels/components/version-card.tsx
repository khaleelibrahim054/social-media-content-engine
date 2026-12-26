import { VideoPlayer } from "@/components/shared/video-player";
import { Badge } from "@/components/ui/badge";
import { formatDateTime } from "@/lib/format";
import { t } from "@/lib/i18n";
import type { ReelVersion } from "@/services/types";
import { ScriptView } from "./script-view";

interface VersionCardProps {
  reelId: string;
  version: ReelVersion;
  current: boolean;
  approved: boolean;
  timezone: string;
}

export function VersionCard({ reelId, version, current, approved, timezone }: VersionCardProps) {
  return (
    <section aria-label={t("reels.version_n", { n: version.version })} className="flex min-w-0 flex-col gap-3 rounded-lg border border-border bg-card p-3">
      <div className="flex flex-wrap items-center gap-2">
        <h3 className="font-semibold">{t("reels.version_n", { n: version.version })}</h3>
        {current && <Badge tone="info">{t("reels.current")}</Badge>}
        {approved && <Badge tone="success">{t("reels.approved_version")}</Badge>}
        <span className="text-xs text-muted-foreground">{formatDateTime(version.createdAt, timezone)}</span>
      </div>
      {version.changesSummary ? <p className="text-sm">{version.changesSummary}</p> : null}
      <VideoPlayer reelId={reelId} version={version.version} />
      <ScriptView version={version} />
    </section>
  );
}
