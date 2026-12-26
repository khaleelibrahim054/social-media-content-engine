import { StatusBadge } from "@/components/shared/status-badge";
import { Badge } from "@/components/ui/badge";
import { Icon } from "@/components/ui/icon";
import { formatDateTime } from "@/lib/format";
import { t } from "@/lib/i18n";
import type { Reel } from "@/services/types";

export function ReelSummary({ reel, timezone }: { reel: Reel; timezone: string }) {
  return (
    <dl className="grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2">
      <div><dt className="text-muted-foreground">{t("reels.page")}</dt><dd>{reel.pageName}</dd></div>
      <div><dt className="text-muted-foreground">{t("reels.status")}</dt><dd className="flex gap-2"><StatusBadge status={reel.status} />{reel.overdue && <Badge tone="danger">{t("reels.overdue")}</Badge>}</dd></div>
      <div><dt className="text-muted-foreground">{t("reels.scheduled_at")}</dt><dd>{formatDateTime(reel.scheduledAt, timezone)}</dd></div>
      {reel.approvedAt && <div><dt className="text-muted-foreground">{t("reels.approved_at")}</dt><dd>{formatDateTime(reel.approvedAt, timezone)}</dd></div>}
      {reel.publishedAt && <div><dt className="text-muted-foreground">{t("reels.published_at")}</dt><dd>{formatDateTime(reel.publishedAt, timezone)}</dd></div>}
      {reel.permalink && (
        <div>
          <dt className="text-muted-foreground">{t("reels.permalink")}</dt>
          <dd><a className="inline-flex items-center gap-1 underline" href={reel.permalink} target="_blank" rel="noreferrer">{t("reels.open_instagram")}<Icon name="external" /></a></dd>
        </div>
      )}
      {reel.lastError && <div className="sm:col-span-2"><dt className="text-muted-foreground">{t("reels.last_error")}</dt><dd role="alert" className="break-words text-destructive">{reel.lastError}</dd></div>}
    </dl>
  );
}
