"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Icon } from "@/components/ui/icon";
import { ReasonDialog } from "@/components/shared/reason-dialog";
import { ErrorNote } from "@/components/shared/state-notes";
import { useMe } from "@/features/auth/hooks/use-me";
import { PERMISSIONS } from "@/constants/permissions";
import { LIMITS } from "@/constants/limits";
import { t } from "@/lib/i18n";
import type { Reel } from "@/services/types";
import { useReelActions } from "../hooks/use-reel-actions";
import { RescheduleDialog } from "./reschedule-dialog";

type Dialogs = "changes" | "reschedule" | "drop" | "regenerate" | null;
const FINAL = ["PUBLISHING", "PUBLISHED", "DROPPED"];
const BUSY = ["GENERATING", "REGENERATING", "PUBLISHING", "PUBLISHED", "DROPPED"];

interface ReelActionsProps {
  reel: Reel;
  timezone: string;
  onDone: () => void;
}

/** Every action a user may take on one reel; each button needs its permission and the right status. */
export function ReelActions({ reel, timezone, onDone }: ReelActionsProps) {
  const { can } = useMe();
  const [dialog, setDialog] = useState<Dialogs>(null);
  const actions = useReelActions(reel, onDone, timezone);
  const awaiting = reel.status === "AWAITING_APPROVAL";
  const close = (open: boolean) => {
    if (open) return;
    setDialog(null);
    actions.clearError();
  };
  const finish = async (ok: Promise<boolean>) => {
    if (await ok) setDialog(null);
  };

  return (
    <div className="flex flex-col gap-2">
      <div className="flex flex-wrap gap-2">
        {awaiting && can(PERMISSIONS.reelsApprove) && (
          <Button disabled={actions.pending} onClick={() => actions.approve()}><Icon name="approve" />{t("reels.action.approve")}</Button>
        )}
        {awaiting && can(PERMISSIONS.reelsComment) && (
          <Button variant="outline" onClick={() => setDialog("changes")}><Icon name="comment" />{t("reels.action.changes")}</Button>
        )}
        {!FINAL.includes(reel.status) && can(PERMISSIONS.reelsReschedule) && (
          <Button variant="outline" onClick={() => setDialog("reschedule")}><Icon name="reschedule" />{t("reels.action.reschedule")}</Button>
        )}
        {!FINAL.includes(reel.status) && can(PERMISSIONS.reelsDrop) && (
          <Button variant="outline" onClick={() => setDialog("drop")}><Icon name="drop" />{t("reels.action.drop")}</Button>
        )}
        {reel.status === "FAILED" && (can(PERMISSIONS.reelsPublishRetry) || can(PERMISSIONS.reelsRegenerate)) && (
          <Button variant="outline" disabled={actions.pending} onClick={() => actions.retry()}><Icon name="retry" />{t("reels.action.retry")}</Button>
        )}
        {!BUSY.includes(reel.status) && can(PERMISSIONS.reelsRegenerate) && (
          <Button variant="outline" onClick={() => setDialog("regenerate")}><Icon name="regenerate" />{t("reels.action.regenerate")}</Button>
        )}
      </div>
      {dialog === null && <ErrorNote message={actions.error} />}
      {dialog === "changes" && (
        <ReasonDialog open onOpenChange={close} title={t("reels.changes.title")} label={t("reels.changes.label")} submitLabel={t("reels.changes.submit")}
          maxLength={LIMITS.commentMaxLength} pending={actions.pending} error={actions.error} onSubmit={(text) => finish(actions.requestChanges(text))} />
      )}
      {dialog === "drop" && (
        <ReasonDialog open onOpenChange={close} title={t("reels.drop.title")} label={t("reels.drop.label")} submitLabel={t("reels.drop.submit")}
          pending={actions.pending} error={actions.error} onSubmit={(text) => finish(actions.drop(text))} />
      )}
      {dialog === "regenerate" && (
        <ReasonDialog open onOpenChange={close} title={t("reels.regenerate.title")} label={t("reels.regenerate.label")} submitLabel={t("reels.regenerate.submit")}
          pending={actions.pending} error={actions.error} onSubmit={(text) => finish(actions.regenerate(text))} />
      )}
      {dialog === "reschedule" && (
        <RescheduleDialog open onOpenChange={close} scheduledAt={reel.scheduledAt} timezone={timezone} pending={actions.pending} error={actions.error}
          onPick={(value) => finish(actions.reschedule(value))} onNextSlot={() => finish(actions.rescheduleNextSlot())} />
      )}
    </div>
  );
}
