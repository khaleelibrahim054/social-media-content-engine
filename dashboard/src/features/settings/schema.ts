import { z } from "zod";
import { LATE_APPROVAL_POLICIES } from "@/constants/enums";
import { SETTINGS_RANGES } from "@/constants/limits";
import { t } from "@/lib/i18n";
import type { RuntimeSettings } from "@/services/types";

const whole = (range: { min: number; max: number }) =>
  z.number({ error: t("settings.error.number") }).int(t("settings.error.number")).min(range.min, t("settings.error.range", range)).max(range.max, t("settings.error.range", range));

const list = z
  .string()
  .transform((text) => text.split(",").map((s) => s.trim()).filter(Boolean))
  .pipe(z.array(z.string()).min(1, t("settings.error.list")));

export const settingsSchema = z.object({
  generateLeadHours: whole(SETTINGS_RANGES.generateLeadHours),
  remindBeforeHours: whole(SETTINGS_RANGES.remindBeforeHours),
  lateApprovalPolicy: z.enum(LATE_APPROVAL_POLICIES),
  minPlannedAhead: whole(SETTINGS_RANGES.minPlannedAhead),
  planWeekday: whole(SETTINGS_RANGES.planWeekday),
  planHorizonDays: whole(SETTINGS_RANGES.planHorizonDays),
  metricsIntervalHours: whole(SETTINGS_RANGES.metricsIntervalHours),
  metricsWindowDays: whole(SETTINGS_RANGES.metricsWindowDays),
  ttsVoices: list,
  ttsEmotions: list,
  scenePaddingSec: z
    .number({ error: t("settings.error.number") })
    .min(SETTINGS_RANGES.scenePaddingSec.min, t("settings.error.range", SETTINGS_RANGES.scenePaddingSec))
    .max(SETTINGS_RANGES.scenePaddingSec.max, t("settings.error.range", SETTINGS_RANGES.scenePaddingSec)),
});

export type SettingsFormInput = z.input<typeof settingsSchema>;
export type SettingsPayload = z.output<typeof settingsSchema>;

export const toFormValues = (s: RuntimeSettings): SettingsFormInput => ({
  ...s,
  ttsVoices: s.ttsVoices.join(", "),
  ttsEmotions: s.ttsEmotions.join(", "),
});
