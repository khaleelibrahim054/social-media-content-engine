"use client";

import useSWR, { useSWRConfig } from "swr";
import { useAction } from "@/components/shared/use-action";
import { apiFetcher } from "@/services/api";
import { calendarUrl, rescheduleReel } from "@/services/reels-service";
import type { CalendarItem } from "@/services/types";
import type { RescheduleRequest } from "../lib/calendar-math";

export function useCalendar(from: string, to: string, pageId: string | null) {
  const key = calendarUrl(from, to, pageId);
  const { data, error, isLoading, mutate } = useSWR<CalendarItem[]>(key, apiFetcher);
  const { mutate: mutateGlobal } = useSWRConfig();
  const action = useAction();

  const reschedule = async ({ reelId, scheduledAt }: RescheduleRequest) => {
    const result = await action.run(() => rescheduleReel(reelId, { scheduledAt }));
    await mutate();
    await mutateGlobal((k) => typeof k === "string" && k.includes("/reels"));
    return result.ok;
  };

  return { items: data ?? [], error, isLoading, reschedule, pending: action.pending, actionError: action.error };
}
