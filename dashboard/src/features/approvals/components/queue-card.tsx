"use client";

import Link from "next/link";
import { mutate } from "swr";
import { Loading } from "@/components/shared/state-notes";
import { VideoPlayer } from "@/components/shared/video-player";
import { ROUTES } from "@/constants/routes";
import { formatDateTime } from "@/lib/format";
import { t } from "@/lib/i18n";
import { Badge } from "@/components/ui/badge";
import { ReelActions } from "@/features/reels/components/reel-actions";
import { ScriptView } from "@/features/reels/components/script-view";
import { usePageTimezone } from "@/features/reels/hooks/use-page-timezone";
import type { Reel } from "@/services/types";
import { useQueueDetail } from "../hooks/use-approval-queue";

export function QueueCard({ reel, onChanged }: { reel: Reel; onChanged: () => void }) {
  const { data, mutate: refresh } = useQueueDetail(reel.id);
  const timezone = usePageTimezone(reel.pageId);
  const version = data?.versions.find((v) => v.version === reel.currentVersion);
  return (
    <article className="rounded-lg border border-border bg-card p-3 sm:p-4">
      <header className="mb-3 flex flex-wrap items-center gap-2">
        <h2 className="text-lg font-semibold"><Link className="underline" href={ROUTES.reel(reel.id)}>{reel.title}</Link></h2>
        <Badge>{reel.pageName}</Badge>
        {reel.overdue && <Badge tone="danger">{t("reels.overdue")}</Badge>}
        <span className="text-sm text-muted-foreground">{formatDateTime(reel.scheduledAt, timezone)} · {t("reels.version_n", { n: reel.currentVersion })}</span>
      </header>
      <div className="grid gap-4 md:grid-cols-[15rem_1fr]">
        <VideoPlayer reelId={reel.id} version={reel.currentVersion} />
        {version ? <ScriptView version={version} /> : <Loading />}
      </div>
      <div className="mt-4">
        <ReelActions reel={reel} timezone={timezone} onDone={() => { void refresh(); void mutate(() => true); onChanged(); }} />
      </div>
    </article>
  );
}
