"use client";

import { useRouter } from "next/navigation";
import { PageHeader } from "@/components/shared/page-header";
import { ROUTES } from "@/constants/routes";
import { t } from "@/lib/i18n";
import { PageEditorForm } from "../components/page-editor-form";

export function PageNewView() {
  const router = useRouter();
  return (
    <>
      <PageHeader title={t("pages.new.title")} />
      <PageEditorForm onSaved={(page) => router.replace(ROUTES.page(page.id))} />
    </>
  );
}
