"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/select";
import { Input } from "@/components/ui/input";
import { FormField } from "@/components/shared/form-field";
import { ErrorNote } from "@/components/shared/state-notes";
import { LATE_APPROVAL_POLICIES, LATE_APPROVAL_POLICY_LABELS, WEEKDAYS, WEEKDAY_KEYS } from "@/constants/enums";
import { t } from "@/lib/i18n";
import type { RuntimeSettings } from "@/services/types";
import { settingsSchema, toFormValues, type SettingsFormInput, type SettingsPayload } from "../schema";
import { NumberField } from "./number-field";

interface SettingsFormProps {
  settings: RuntimeSettings;
  pending: boolean;
  error: string | null;
  saved: boolean;
  onSubmit: (values: SettingsPayload) => void;
}

export function SettingsForm({ settings, pending, error, saved, onSubmit }: SettingsFormProps) {
  const { register, handleSubmit, formState: { errors } } = useForm<SettingsFormInput, unknown, SettingsPayload>({
    resolver: zodResolver(settingsSchema),
    defaultValues: toFormValues(settings),
  });
  const num = (name: keyof SettingsFormInput) => register(name, { valueAsNumber: true });
  const msg = (name: keyof SettingsFormInput) => errors[name]?.message as string | undefined;

  return (
    <form className="grid gap-4 sm:grid-cols-2" noValidate onSubmit={handleSubmit(onSubmit)}>
      <NumberField id="generateLeadHours" label={t("settings.generate_lead_hours")} registration={num("generateLeadHours")} error={msg("generateLeadHours")} />
      <NumberField id="remindBeforeHours" label={t("settings.remind_before_hours")} registration={num("remindBeforeHours")} error={msg("remindBeforeHours")} />
      <FormField id="lateApprovalPolicy" label={t("settings.late_approval_policy")}>
        <Select id="lateApprovalPolicy" {...register("lateApprovalPolicy")}>
          {LATE_APPROVAL_POLICIES.map((p) => <option key={p} value={p}>{t(LATE_APPROVAL_POLICY_LABELS[p])}</option>)}
        </Select>
      </FormField>
      <NumberField id="minPlannedAhead" label={t("settings.min_planned_ahead")} registration={num("minPlannedAhead")} error={msg("minPlannedAhead")} />
      <FormField id="planWeekday" label={t("settings.plan_weekday")}>
        <Select id="planWeekday" {...register("planWeekday", { valueAsNumber: true })}>
          {WEEKDAYS.map((d) => <option key={d} value={d}>{t(`weekday.${WEEKDAY_KEYS[d]}`)}</option>)}
        </Select>
      </FormField>
      <NumberField id="planHorizonDays" label={t("settings.plan_horizon_days")} registration={num("planHorizonDays")} error={msg("planHorizonDays")} />
      <NumberField id="metricsIntervalHours" label={t("settings.metrics_interval_hours")} registration={num("metricsIntervalHours")} error={msg("metricsIntervalHours")} />
      <NumberField id="metricsWindowDays" label={t("settings.metrics_window_days")} registration={num("metricsWindowDays")} error={msg("metricsWindowDays")} />
      <NumberField id="scenePaddingSec" label={t("settings.scene_padding_sec")} step="0.1" registration={num("scenePaddingSec")} error={msg("scenePaddingSec")} />
      <FormField id="ttsVoices" label={t("settings.tts_voices")} hint={t("settings.list_hint")} error={msg("ttsVoices")}>
        <Input id="ttsVoices" {...register("ttsVoices")} />
      </FormField>
      <FormField id="ttsEmotions" label={t("settings.tts_emotions")} hint={t("settings.list_hint")} error={msg("ttsEmotions")}>
        <Input id="ttsEmotions" {...register("ttsEmotions")} />
      </FormField>
      <div className="flex flex-col gap-2 sm:col-span-2">
        <ErrorNote message={error} />
        {saved ? <p role="status" className="text-sm">{t("settings.saved")}</p> : null}
        <Button type="submit" className="self-start" disabled={pending}>{t("common.save")}</Button>
      </div>
    </form>
  );
}
