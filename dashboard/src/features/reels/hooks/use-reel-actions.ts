"use client";

import { useAction } from "@/components/shared/use-action";
import { localInputToIso } from "@/lib/format";
import {
  approveReel, commentReel, dropReel, regenerateReel, rescheduleReel, retryReel,
} from "@/services/reels-service";
import type { Reel } from "@/services/types";

/** Every state-changing reel call from the dashboard; `onDone` refreshes the caller's data. */
export function useReelActions(reel: Reel, onDone: () => void, timezone: string) {
  const { run, pending, error, clearError } = useAction();

  const after = async (call: Parameters<typeof run>[0]): Promise<boolean> => {
    const result = await run(call);
    if (result.ok) onDone();
    return result.ok;
  };

  return {
    pending,
    error,
    clearError,
    approve: () => after(() => approveReel(reel.id, reel.currentVersion)),
    requestChanges: (comment: string) => after(() => commentReel(reel.id, reel.currentVersion, comment)),
    drop: (reason: string) => after(() => dropReel(reel.id, reason)),
    retry: () => after(() => retryReel(reel.id)),
    regenerate: (reason: string) => after(() => regenerateReel(reel.id, reason)),
    reschedule: (localValue: string) => after(() => rescheduleReel(reel.id, { scheduledAt: localInputToIso(localValue, timezone) })),
    rescheduleNextSlot: () => after(() => rescheduleReel(reel.id, { nextFreeSlot: true })),
  };
}
