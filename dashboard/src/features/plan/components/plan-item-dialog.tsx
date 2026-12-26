"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { FormField } from "@/components/shared/form-field";
import { ErrorNote } from "@/components/shared/state-notes";
import { isoToLocalInput, localInputToIso } from "@/lib/format";
import { t } from "@/lib/i18n";
import type { PlanItem, PlanItemWrite } from "@/services/types";
import { planItemSchema, type PlanItemValues } from "../schema";

interface PlanItemDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  item: PlanItem | null;
  timezone: string;
  pending: boolean;
  error: string | null;
  onSubmit: (body: PlanItemWrite) => void;
}

const defaults = (item: PlanItem | null, timezone: string): PlanItemValues => ({
  title: item?.title ?? "", goal: item?.goal ?? "", hook: item?.hook ?? "", topic: item?.topic ?? "",
  lengthSec: String(item?.lengthSec ?? 30),
  scheduledAt: item?.scheduledAt ? isoToLocalInput(item.scheduledAt, timezone) : "",
});

export function PlanItemDialog({ open, onOpenChange, item, timezone, pending, error, onSubmit }: PlanItemDialogProps) {
  const { register, handleSubmit, formState: { errors } } = useForm<PlanItemValues>({
    resolver: zodResolver(planItemSchema),
    defaultValues: defaults(item, timezone),
  });

  const submit = handleSubmit((values) =>
    onSubmit({
      title: values.title.trim(), goal: values.goal, hook: values.hook, topic: values.topic,
      lengthSec: Number(values.lengthSec),
      scheduledAt: values.scheduledAt ? localInputToIso(values.scheduledAt, timezone) : null,
    }),
  );

  return (
    <Dialog open={open} onOpenChange={onOpenChange} title={item ? t("plan.edit") : t("plan.add")}>
      <form className="flex flex-col gap-3" noValidate onSubmit={submit}>
        <FormField id="plan-title" label={t("plan.title")} error={errors.title?.message}><Input id="plan-title" {...register("title")} /></FormField>
        <FormField id="plan-goal" label={t("plan.goal")} error={errors.goal?.message}><Textarea id="plan-goal" {...register("goal")} /></FormField>
        <FormField id="plan-hook" label={t("plan.hook")} error={errors.hook?.message}><Textarea id="plan-hook" {...register("hook")} /></FormField>
        <FormField id="plan-topic" label={t("plan.topic")} error={errors.topic?.message}><Input id="plan-topic" {...register("topic")} /></FormField>
        <FormField id="plan-length" label={t("plan.length")} error={errors.lengthSec?.message}><Input id="plan-length" inputMode="numeric" {...register("lengthSec")} /></FormField>
        <FormField id="plan-when" label={t("plan.scheduled_at", { zone: timezone })}><Input id="plan-when" type="datetime-local" {...register("scheduledAt")} /></FormField>
        <ErrorNote message={error} />
        <div className="flex justify-end gap-2">
          <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>{t("common.cancel")}</Button>
          <Button type="submit" disabled={pending}>{t("plan.save")}</Button>
        </div>
      </form>
    </Dialog>
  );
}
