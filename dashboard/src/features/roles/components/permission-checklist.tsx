import { t } from "@/lib/i18n";
import type { PermissionInfo } from "@/services/types";

interface PermissionChecklistProps {
  catalogue: PermissionInfo[];
  value: string[];
  disabled?: boolean;
  onChange: (keys: string[]) => void;
}

export const permissionLabel = (key: string): string => {
  const labelKey = `permission.${key.replace(":", ".")}`;
  const label = t(labelKey);
  return label === labelKey ? key : label;
};

export function PermissionChecklist({ catalogue, value, disabled, onChange }: PermissionChecklistProps) {
  const toggle = (key: string) => onChange(value.includes(key) ? value.filter((k) => k !== key) : [...value, key]);
  return (
    <fieldset className="grid gap-2 sm:grid-cols-2">
      <legend className="mb-1 text-sm font-medium">{t("roles.permissions")}</legend>
      {catalogue.map((permission) => (
        <label key={permission.key} className="flex items-center gap-2 text-sm">
          <input type="checkbox" disabled={disabled} checked={value.includes(permission.key)} onChange={() => toggle(permission.key)} />
          {permissionLabel(permission.key)}
        </label>
      ))}
    </fieldset>
  );
}
