import { t } from "@/lib/i18n";
import type { Role } from "@/services/types";

interface RolePickerProps {
  roles: Role[];
  value: string[];
  onChange: (ids: string[]) => void;
}

export function RolePicker({ roles, value, onChange }: RolePickerProps) {
  const toggle = (id: string) => onChange(value.includes(id) ? value.filter((v) => v !== id) : [...value, id]);
  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="mb-1 text-sm font-medium">{t("users.roles")}</legend>
      {roles.map((role) => (
        <label key={role.id} className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={value.includes(role.id)} onChange={() => toggle(role.id)} />
          {role.name}
        </label>
      ))}
    </fieldset>
  );
}
