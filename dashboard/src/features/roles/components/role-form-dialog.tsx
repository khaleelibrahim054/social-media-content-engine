"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { FormField } from "@/components/shared/form-field";
import { ErrorNote } from "@/components/shared/state-notes";
import { LIMITS } from "@/constants/limits";
import { t } from "@/lib/i18n";
import type { PermissionInfo, Role } from "@/services/types";
import { PermissionChecklist } from "./permission-checklist";

export interface RoleFormValues {
  name: string;
  description: string;
  permissions: string[];
}

interface RoleFormDialogProps {
  role: Role | null; // null = create
  catalogue: PermissionInfo[];
  pending: boolean;
  error: string | null;
  onOpenChange: (open: boolean) => void;
  onSubmit: (values: RoleFormValues) => void;
}

export function RoleFormDialog({ role, catalogue, pending, error, onOpenChange, onSubmit }: RoleFormDialogProps) {
  const [name, setName] = useState(role?.name ?? "");
  const [description, setDescription] = useState(role?.description ?? "");
  const [permissions, setPermissions] = useState<string[]>(role?.permissions ?? []);
  const valid = name.trim() !== "";

  return (
    <Dialog open onOpenChange={onOpenChange} title={role ? t("roles.edit") : t("roles.create")} className="max-w-2xl">
      <form
        className="flex flex-col gap-4"
        onSubmit={(event) => {
          event.preventDefault();
          if (valid) onSubmit({ name: name.trim(), description: description.trim(), permissions });
        }}
      >
        <FormField id="role-name" label={t("roles.name")}>
          <Input id="role-name" maxLength={LIMITS.nameMaxLength} value={name} onChange={(e) => setName(e.target.value)} />
        </FormField>
        <FormField id="role-description" label={t("roles.description")}>
          <Textarea id="role-description" className="min-h-16" value={description} onChange={(e) => setDescription(e.target.value)} />
        </FormField>
        <PermissionChecklist catalogue={catalogue} value={permissions} onChange={setPermissions} />
        <ErrorNote message={error} />
        <div className="flex justify-end gap-2">
          <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>{t("common.cancel")}</Button>
          <Button type="submit" disabled={!valid || pending}>{t("common.save")}</Button>
        </div>
      </form>
    </Dialog>
  );
}
