"use client";

import { useRouter } from "next/navigation";
import { PageHeader } from "@/components/shared/page-header";
import { Loading, LoadError } from "@/components/shared/state-notes";
import { ROUTES } from "@/constants/routes";
import { t } from "@/lib/i18n";
import { PageEditorForm } from "../components/page-editor-form";
import { usePage } from "../hooks/use-pages";

export function PageEditorView({ pageId }: { pageId: string }) {
  const router = useRouter();
  const { page, error, isLoading, refresh } = usePage(pageId);

  if (isLoading) return <Loading />;
  if (error || !page) return <LoadError error={error ?? new Error()} />;

  return (
    <>
      <PageHeader title={t("pages.edit.title", { name: page.name })} />
      {/* Re-keyed on save so the form shows the stored values (the token field is cleared). */}
      <PageEditorForm
        key={`${page.id}-${page.igConnected}`}
        page={page}
        onSaved={async () => {
          await refresh();
          router.push(ROUTES.pages);
        }}
      />
    </>
  );
}
