"use client";

import type { UseFormReturn } from "react-hook-form";
import { Input } from "@/components/ui/input";
import { FormField } from "@/components/shared/form-field";
import { t } from "@/lib/i18n";
import type { Page } from "@/services/types";
import type { PageFormValues } from "../schema";
import { TestButton } from "./test-button";
import { testInstagram, testTelegram } from "@/services/pages-service";

interface ConnectionsStepProps {
  form: UseFormReturn<PageFormValues>;
  page?: Page;
}

export function ConnectionsStep({ form, page }: ConnectionsStepProps) {
  const { register, formState: { errors } } = form;
  return (
    <>
      <FormField id="page-ig-user" label={t("pages.ig_user_id")}>
        <Input id="page-ig-user" {...register("igUserId")} />
      </FormField>
      <FormField id="page-ig-token" label={t("pages.ig_token")} hint={page?.igConnected ? t("pages.ig_token.stored") : t("pages.ig_token.write_only")}>
        <Input id="page-ig-token" type="password" autoComplete="off" {...register("igAccessToken")} />
      </FormField>
      <FormField id="page-ig-expiry" label={t("pages.ig_expiry")}>
        <Input id="page-ig-expiry" type="datetime-local" {...register("igTokenExpiresAt")} />
      </FormField>
      <FormField id="page-telegram" label={t("pages.telegram_chat")} error={errors.telegramChatId?.message}>
        <Input id="page-telegram" inputMode="numeric" {...register("telegramChatId")} />
      </FormField>
      {page ? (
        <div className="flex flex-col gap-3">
          <p className="text-xs text-muted-foreground">{t("pages.test.hint")}</p>
          <TestButton label={t("pages.test_instagram")} run={() => testInstagram(page.id)} />
          <TestButton label={t("pages.test_telegram")} run={() => testTelegram(page.id)} />
        </div>
      ) : null}
    </>
  );
}

