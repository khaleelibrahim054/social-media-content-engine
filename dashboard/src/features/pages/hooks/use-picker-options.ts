"use client";

import useSWR from "swr";
import { API_ROUTES } from "@/services/api-routes";
import { apiFetcher } from "@/services/api";
import type { RuntimeSettings } from "@/services/types";

const withCurrent = (options: string[], current: string): string[] =>
  current && !options.includes(current) ? [current, ...options] : options;

/** Voices and emotions come from the runtime settings; without access the current value is the only choice. */
export function usePickerOptions(voice: string, emotion: string) {
  const { data } = useSWR<RuntimeSettings>(API_ROUTES.settings, apiFetcher, { shouldRetryOnError: false });
  return {
    voices: withCurrent(data?.ttsVoices ?? [], voice),
    emotions: withCurrent(data?.ttsEmotions ?? [], emotion),
  };
}
