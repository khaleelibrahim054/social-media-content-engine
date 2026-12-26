import { Select } from "@/components/ui/select";
import { JOB_STATUSES, JOB_STATUS_LABELS, JOB_TYPES, JOB_TYPE_LABELS } from "@/constants/enums";
import { t } from "@/lib/i18n";

interface JobsFiltersProps {
  status: string | null;
  type: string | null;
  onChange: (change: { status?: string | null; type?: string | null; page: number }) => void;
}

export function JobsFilters({ status, type, onChange }: JobsFiltersProps) {
  return (
    <div className="mb-3 flex flex-wrap gap-3">
      <div className="flex flex-col gap-1">
        <label htmlFor="jobs-status" className="text-sm font-medium">{t("jobs.filter.status")}</label>
        <Select id="jobs-status" value={status ?? ""} onChange={(e) => onChange({ status: e.target.value || null, page: 1 })}>
          <option value="">{t("common.all")}</option>
          {JOB_STATUSES.map((s) => <option key={s} value={s}>{t(JOB_STATUS_LABELS[s])}</option>)}
        </Select>
      </div>
      <div className="flex flex-col gap-1">
        <label htmlFor="jobs-type" className="text-sm font-medium">{t("jobs.filter.type")}</label>
        <Select id="jobs-type" value={type ?? ""} onChange={(e) => onChange({ type: e.target.value || null, page: 1 })}>
          <option value="">{t("common.all")}</option>
          {JOB_TYPES.map((s) => <option key={s} value={s}>{t(JOB_TYPE_LABELS[s])}</option>)}
        </Select>
      </div>
    </div>
  );
}
