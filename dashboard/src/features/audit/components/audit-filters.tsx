import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { t } from "@/lib/i18n";
import type { User } from "@/services/types";

export interface AuditFilterValues {
  action: string | null;
  entityType: string | null;
  actor: string | null;
  from: string | null;
  to: string | null;
}

interface AuditFiltersProps {
  values: AuditFilterValues;
  users: User[];
  onChange: (change: Partial<AuditFilterValues> & { page: number }) => void;
}

const field = "flex min-w-40 flex-1 flex-col gap-1 text-sm font-medium";

export function AuditFilters({ values, users, onChange }: AuditFiltersProps) {
  const text = (key: "action" | "entityType") => (e: React.ChangeEvent<HTMLInputElement>) =>
    onChange({ [key]: e.target.value || null, page: 1 });
  return (
    <div className="mb-3 flex flex-wrap gap-3">
      <label className={field}>
        {t("audit.filter.action")}
        <Input value={values.action ?? ""} onChange={text("action")} />
      </label>
      <label className={field}>
        {t("audit.filter.entity_type")}
        <Input value={values.entityType ?? ""} onChange={text("entityType")} />
      </label>
      <label className={field}>
        {t("audit.filter.actor")}
        <Select value={values.actor ?? ""} onChange={(e) => onChange({ actor: e.target.value || null, page: 1 })}>
          <option value="">{t("common.all")}</option>
          {users.map((u) => <option key={u.id} value={u.id}>{u.name}</option>)}
        </Select>
      </label>
      <label className={field}>
        {t("audit.filter.from")}
        <Input type="datetime-local" value={values.from ?? ""} onChange={(e) => onChange({ from: e.target.value || null, page: 1 })} />
      </label>
      <label className={field}>
        {t("audit.filter.to")}
        <Input type="datetime-local" value={values.to ?? ""} onChange={(e) => onChange({ to: e.target.value || null, page: 1 })} />
      </label>
    </div>
  );
}
