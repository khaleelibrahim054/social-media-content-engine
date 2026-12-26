"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { FormField } from "@/components/shared/form-field";
import { ErrorNote } from "@/components/shared/state-notes";
import { LIMITS } from "@/constants/limits";
import { t } from "@/lib/i18n";
import type { Role, User } from "@/services/types";
import { RolePicker } from "./role-picker";

export interface UserFormValues {
  email: string;
  name: string;
  roleIds: string[];
}

interface UserFormDialogProps {
  user: User | null; // null = invite
  roles: Role[];
  pending: boolean;
  error: string | null;
  onOpenChange: (open: boolean) => void;
  onSubmit: (values: UserFormValues) => void;
}

/** Invite (no user) or edit (name + roles; email is fixed). Mount it only while open. */
export function UserFormDialog({ user, roles, pending, error, onOpenChange, onSubmit }: UserFormDialogProps) {
  const [email, setEmail] = useState(user?.email ?? "");
  const [name, setName] = useState(user?.name ?? "");
  const [roleIds, setRoleIds] = useState<string[]>(user?.roles.map((r) => r.id) ?? []);
  const valid = name.trim() !== "" && (user !== null || email.trim().length >= 3);

  return (
    <Dialog open onOpenChange={onOpenChange} title={user ? t("users.edit") : t("users.invite")}>
      <form
        className="flex flex-col gap-4"
        onSubmit={(event) => {
          event.preventDefault();
          if (valid) onSubmit({ email: email.trim(), name: name.trim(), roleIds });
        }}
      >
        <FormField id="user-email" label={t("auth.email")}>
          <Input id="user-email" type="email" disabled={user !== null} maxLength={LIMITS.emailMaxLength} value={email} onChange={(e) => setEmail(e.target.value)} />
        </FormField>
        <FormField id="user-name" label={t("users.name")}>
          <Input id="user-name" maxLength={LIMITS.nameMaxLength} value={name} onChange={(e) => setName(e.target.value)} />
        </FormField>
        <RolePicker roles={roles} value={roleIds} onChange={setRoleIds} />
        <ErrorNote message={error} />
        <div className="flex justify-end gap-2">
          <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>{t("common.cancel")}</Button>
          <Button type="submit" disabled={!valid || pending}>{user ? t("common.save") : t("users.invite_submit")}</Button>
        </div>
      </form>
    </Dialog>
  );
}
