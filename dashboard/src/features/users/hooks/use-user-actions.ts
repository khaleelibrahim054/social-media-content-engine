"use client";

import { useState } from "react";
import { useAction } from "@/components/shared/use-action";
import { disableUser, enableUser, inviteUser, updateUser, userResetLink } from "@/services/admin-service";
import type { ResetLink, User } from "@/services/types";
import type { UserFormValues } from "../components/user-form-dialog";
import type { UserAction } from "../components/users-table";

export type UserDialog = { kind: "form"; user: User | null } | { kind: "disable"; user: User } | null;

/** Owns the dialog state and every mutation of the users screen; `link` is the one-time reset link, shown once. */
export function useUserActions(refresh: () => Promise<unknown>) {
  const [dialog, setDialog] = useState<UserDialog>(null);
  const [link, setLink] = useState<ResetLink | null>(null);
  const action = useAction();

  const finish = async (ok: boolean) => {
    if (!ok) return;
    setDialog(null);
    await refresh();
  };

  const start = async (kind: UserAction, user: User) => {
    if (kind === "edit") return setDialog({ kind: "form", user });
    if (kind === "disable") return setDialog({ kind: "disable", user });
    if (kind === "enable") return finish((await action.run(() => enableUser(user.id))).ok);
    const result = await action.run(() => userResetLink(user.id));
    if (result.ok) setLink(result.data);
  };

  const submitForm = async (user: User | null, values: UserFormValues) => {
    if (user) return finish((await action.run(() => updateUser(user.id, { name: values.name, roleIds: values.roleIds }))).ok);
    const result = await action.run(() => inviteUser(values));
    if (!result.ok) return;
    setLink(result.data);
    await finish(true);
  };

  const submitDisable = async (user: User, reason: string | null) =>
    finish((await action.run(() => disableUser(user.id, reason))).ok);

  return {
    dialog,
    link,
    action,
    invite: () => setDialog({ kind: "form", user: null }),
    closeDialog: () => { setDialog(null); action.clearError(); },
    closeLink: () => setLink(null),
    start,
    submitForm,
    submitDisable,
  };
}
