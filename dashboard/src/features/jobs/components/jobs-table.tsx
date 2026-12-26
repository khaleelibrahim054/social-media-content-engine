import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Icon } from "@/components/ui/icon";
import { DataTable, type Column } from "@/components/shared/data-table";
import { JOB_STATUS_LABELS, JOB_TYPE_LABELS } from "@/constants/enums";
import { formatDateTime } from "@/lib/format";
import { t } from "@/lib/i18n";
import type { Job } from "@/services/types";

export const canRetryJob = (job: Job): boolean => job.status === "Failed" || job.status === "Dead";

interface JobsTableProps {
  jobs: Job[];
  canRetry: boolean;
  pending: boolean;
  onRetry: (job: Job) => void;
}

export function JobsTable({ jobs, canRetry, pending, onRetry }: JobsTableProps) {
  const columns: Column<Job>[] = [
    { key: "type", header: t("jobs.col.type"), cell: (j) => t(JOB_TYPE_LABELS[j.type as keyof typeof JOB_TYPE_LABELS] ?? j.type) },
    {
      key: "status",
      header: t("jobs.col.status"),
      cell: (j) => (
        <Badge tone={canRetryJob(j) ? "danger" : j.status === "Done" ? "success" : "info"}>
          {t(JOB_STATUS_LABELS[j.status])}
        </Badge>
      ),
    },
    { key: "attempts", header: t("jobs.col.attempts"), cell: (j) => `${j.attempts}/${j.maxAttempts}` },
    { key: "runAfter", header: t("jobs.col.run_after"), cell: (j) => formatDateTime(j.runAfter) },
    { key: "error", header: t("jobs.col.error"), className: "max-w-xs whitespace-pre-wrap break-words", cell: (j) => j.lastError ?? "—" },
    {
      key: "actions",
      header: t("jobs.col.actions"),
      cell: (j) =>
        canRetry && canRetryJob(j) ? (
          <Button size="sm" variant="outline" disabled={pending} onClick={() => onRetry(j)}>
            <Icon name="retry" />
            {t("jobs.retry")}
          </Button>
        ) : null,
    },
  ];
  return <DataTable columns={columns} rows={jobs} rowKey={(j) => j.id} emptyMessage={t("jobs.empty")} caption={t("jobs.title")} />;
}
