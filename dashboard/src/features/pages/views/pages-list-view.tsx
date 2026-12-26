"use client";

import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Icon } from "@/components/ui/icon";
import { Can } from "@/components/shared/can";
import { DataTable, type Column } from "@/components/shared/data-table";
import { PageHeader } from "@/components/shared/page-header";
import { Loading, LoadError } from "@/components/shared/state-notes";
import { PERMISSIONS } from "@/constants/permissions";
import { ROUTES } from "@/constants/routes";
import { t } from "@/lib/i18n";
import type { Page } from "@/services/types";
import { usePages } from "../hooks/use-pages";

const COLUMNS: readonly Column<Page>[] = [
  { key: "name", header: t("pages.name"), cell: (page) => <Link className="font-medium underline" href={ROUTES.page(page.id)}>{page.name}</Link> },
  { key: "slug", header: t("pages.slug"), cell: (page) => page.slug },
  { key: "timezone", header: t("pages.timezone"), cell: (page) => page.timezone },
  { key: "ig", header: t("pages.col.instagram"), cell: (page) => <Badge tone={page.igConnected ? "success" : "muted"}>{page.igConnected ? t("pages.connected") : t("pages.not_connected")}</Badge> },
  { key: "active", header: t("pages.active"), cell: (page) => <Badge tone={page.active ? "success" : "muted"}>{page.active ? t("common.yes") : t("common.no")}</Badge> },
];

export function PagesListView() {
  const { pages, error, isLoading } = usePages();
  return (
    <>
      <PageHeader
        title={t("pages.title")}
        actions={
          <Can permission={PERMISSIONS.pagesManage}>
            <Button asChild>
              <Link href={ROUTES.pageNew}><Icon name="add" />{t("pages.new")}</Link>
            </Button>
          </Can>
        }
      />
      <LoadError error={error} />
      {isLoading ? <Loading /> : <DataTable caption={t("pages.title")} columns={COLUMNS} rows={pages} rowKey={(page) => page.id} emptyMessage={t("pages.empty")} />}
    </>
  );
}
