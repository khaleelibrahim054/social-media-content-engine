"use client";

import { Icon } from "@/components/ui/icon";
import { buttonVariants } from "@/components/ui/button";
import { Pagination } from "@/components/shared/pagination";
import { PageHeader } from "@/components/shared/page-header";
import { LoadError, Loading } from "@/components/shared/state-notes";
import { useMe } from "@/features/auth/hooks/use-me";
import { PERMISSIONS } from "@/constants/permissions";
import { cn } from "@/lib/utils";
import { t } from "@/lib/i18n";
import { AuditFilters } from "../components/audit-filters";
import { AuditTable } from "../components/audit-table";
import { useAudit } from "../hooks/use-audit";

export function AuditView() {
  const { can } = useMe();
  const { filters, setFilters, exportUrl, users, data, error, isLoading } = useAudit(can(PERMISSIONS.usersManage));

  return (
    <>
      <PageHeader
        title={t("audit.title")}
        actions={
          <a href={exportUrl} download className={cn(buttonVariants({ variant: "outline" }))}>
            <Icon name="download" />
            {t("audit.export")}
          </a>
        }
      />
      <AuditFilters values={filters} users={users} onChange={(change) => void setFilters(change)} />
      <LoadError error={error} />
      {isLoading || !data ? (
        <Loading />
      ) : (
        <>
          <AuditTable entries={data.items} />
          <Pagination page={filters.page} total={data.total} onChange={(page) => void setFilters({ page })} />
        </>
      )}
    </>
  );
}
