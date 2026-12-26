"use client";

import { Pagination } from "@/components/shared/pagination";
import { PageHeader } from "@/components/shared/page-header";
import { ErrorNote, LoadError, Loading } from "@/components/shared/state-notes";
import { useAction } from "@/components/shared/use-action";
import { useMe } from "@/features/auth/hooks/use-me";
import { PERMISSIONS } from "@/constants/permissions";
import { t } from "@/lib/i18n";
import { retryJob } from "@/services/admin-service";
import type { Job } from "@/services/types";
import { JobsFilters } from "../components/jobs-filters";
import { JobsTable } from "../components/jobs-table";
import { useJobs } from "../hooks/use-jobs";

export function JobsView() {
  const { filters, setFilters, data, error, isLoading, mutate } = useJobs();
  const { can } = useMe();
  const action = useAction();

  const onRetry = async (job: Job) => {
    const result = await action.run(() => retryJob(job.id));
    if (result.ok) await mutate();
  };

  return (
    <>
      <PageHeader title={t("jobs.title")} description={t("jobs.description")} />
      <JobsFilters status={filters.status} type={filters.type} onChange={(c) => void setFilters(c)} />
      <ErrorNote message={action.error} />
      <LoadError error={error} />
      {isLoading || !data ? (
        <Loading />
      ) : (
        <>
          <JobsTable jobs={data.items} canRetry={can(PERMISSIONS.settingsManage)} pending={action.pending} onRetry={onRetry} />
          <Pagination page={filters.page} total={data.total} onChange={(page) => void setFilters({ page })} />
        </>
      )}
    </>
  );
}
