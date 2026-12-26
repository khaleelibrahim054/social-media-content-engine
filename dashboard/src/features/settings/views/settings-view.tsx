"use client";

import { useState } from "react";
import { PageHeader } from "@/components/shared/page-header";
import { LoadError, Loading } from "@/components/shared/state-notes";
import { useAction } from "@/components/shared/use-action";
import { t } from "@/lib/i18n";
import { updateSettings } from "@/services/admin-service";
import { IntegrationHealthTable } from "../components/integration-health-table";
import { SettingsForm } from "../components/settings-form";
import { useIntegrationHealth, useRuntimeSettings } from "../hooks/use-settings";
import type { SettingsPayload } from "../schema";

export function SettingsView() {
  const settings = useRuntimeSettings();
  const health = useIntegrationHealth();
  const action = useAction();
  const [saved, setSaved] = useState(false);

  const submit = async (values: SettingsPayload) => {
    setSaved(false);
    const result = await action.run(() => updateSettings(values));
    if (!result.ok) return;
    setSaved(true);
    await settings.mutate(result.data, { revalidate: false });
  };

  return (
    <>
      <PageHeader title={t("settings.title")} description={t("settings.description")} />
      <LoadError error={settings.error} />
      {settings.data ? (
        <SettingsForm settings={settings.data} pending={action.pending} error={action.error} saved={saved} onSubmit={submit} />
      ) : (
        <Loading />
      )}
      <h2 className="mb-2 mt-8 text-lg font-semibold">{t("settings.integration.title")}</h2>
      <LoadError error={health.error} />
      {health.data ? <IntegrationHealthTable items={health.data} /> : <Loading />}
    </>
  );
}
