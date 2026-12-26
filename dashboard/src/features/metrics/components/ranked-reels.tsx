import Link from "next/link";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/shared/state-notes";
import { ROUTES } from "@/constants/routes";
import { formatNumber, formatPercent } from "@/lib/format";
import { t } from "@/lib/i18n";
import type { ReelMetrics } from "@/services/types";

export function RankedReels({ title, reels }: { title: string; reels: readonly ReelMetrics[] }) {
  return (
    <Card>
      <CardHeader><CardTitle className="text-base">{title}</CardTitle></CardHeader>
      <CardContent>
        {reels.length === 0 ? <EmptyState message={t("metrics.empty")} /> : (
          <ol className="flex flex-col gap-2 text-sm">
            {reels.map((reel) => (
              <li key={reel.reelId} className="flex flex-wrap justify-between gap-2">
                <Link className="min-w-0 break-words underline" href={ROUTES.reel(reel.reelId)}>{reel.title}</Link>
                <span>{t("metrics.ranked_figures", { views: formatNumber(reel.latest?.views ?? 0), engagement: formatPercent(reel.engagementRate) })}</span>
              </li>
            ))}
          </ol>
        )}
      </CardContent>
    </Card>
  );
}
