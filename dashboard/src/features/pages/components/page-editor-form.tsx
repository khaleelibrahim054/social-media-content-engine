"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useEffect } from "react";
import { useForm } from "react-hook-form";
import { StepDialog, type Step } from "@/components/shared/step-dialog";
import { useAction } from "@/components/shared/use-action";
import { useMe } from "@/features/auth/hooks/use-me";
import { PERMISSIONS } from "@/constants/permissions";
import { t } from "@/lib/i18n";
import { createPage, updatePage } from "@/services/pages-service";
import type { Page } from "@/services/types";
import { usePickerOptions } from "../hooks/use-picker-options";
import { emptyFormValues, pageToFormValues, toPageWrite } from "../mapping";
import { pageFormSchema, STEP_FIELDS, type PageFormValues } from "../schema";
import { AssetsStep } from "./assets-step";
import { BasicsStep } from "./basics-step";
import { BrandStep } from "./brand-step";
import { ConnectionsStep } from "./connections-step";
import { ProfileStep } from "./profile-step";
import { SlotsStep } from "./slots-step";

interface PageEditorFormProps {
  /** Absent when creating: assets and slots need a saved page, so those steps appear in the editor only. */
  page?: Page;
  onSaved: (page: Page) => void;
}

export function PageEditorForm({ page, onSaved }: PageEditorFormProps) {
  const { can } = useMe();
  const canManage = can(PERMISSIONS.pagesManage);
  const action = useAction();
  const form = useForm<PageFormValues>({
    resolver: zodResolver(pageFormSchema),
    defaultValues: page ? pageToFormValues(page) : emptyFormValues(),
  });
  const { voices, emotions } = usePickerOptions(form.getValues("voiceName"), form.getValues("voiceEmotion"));

  useEffect(() => {
    if (!form.getValues("voiceName") && voices[0]) form.setValue("voiceName", voices[0]);
    if (!form.getValues("voiceEmotion") && emotions[0]) form.setValue("voiceEmotion", emotions[0]);
  }, [form, voices, emotions]);

  const validate = (key: keyof typeof STEP_FIELDS) => () => form.trigger([...STEP_FIELDS[key]]);
  const steps: Step[] = [
    { key: "basics", title: t("pages.step.basics"), content: <BasicsStep form={form} />, validate: validate("basics") },
    { key: "profile", title: t("pages.step.profile"), content: <ProfileStep form={form} />, validate: validate("profile") },
    { key: "brand", title: t("pages.step.brand"), content: <BrandStep form={form} />, validate: validate("brand") },
    ...(page ? [
      { key: "assets", title: t("pages.step.assets"), content: <AssetsStep pageId={page.id} canManage={canManage} /> },
      { key: "slots", title: t("pages.step.slots"), content: <SlotsStep pageId={page.id} canManage={canManage} /> },
    ] : []),
    { key: "connections", title: t("pages.step.connections"), content: <ConnectionsStep form={form} page={page} />, validate: validate("connections") },
  ];

  const save = form.handleSubmit(async (values) => {
    const body = toPageWrite(values, page);
    const result = await action.run(() => (page ? updatePage(page.id, body) : createPage(body)));
    if (result.ok) onSaved(result.data);
  });

  return (
    <StepDialog
      steps={steps}
      submitLabel={page ? t("pages.save") : t("pages.create")}
      pending={action.pending || !canManage}
      error={action.error}
      onSubmit={() => void save()}
    />
  );
}
