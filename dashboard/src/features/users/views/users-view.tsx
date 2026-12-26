"use client";

import { Button } from "@/components/ui/button";
import { Icon } from "@/components/ui/icon";
import { PageHeader } from "@/components/shared/page-header";
import { ErrorNote, LoadError, Loading } from "@/components/shared/state-notes";
import { t } from "@/lib/i18n";
import { DisableUserDialog } from "../components/disable-user-dialog";
import { ResetLinkDialog } from "../components/reset-link-dialog";
import { UserFormDialog } from "../components/user-form-dialog";
import { UsersTable } from "../components/users-table";
import { useRoleOptions, useUsers } from "../hooks/use-users";
import { useUserActions } from "../hooks/use-user-actions";

export function UsersView() {
  const users = useUsers();
  const roles = useRoleOptions();
  const state = useUserActions(users.mutate);
  const { dialog, link, action } = state;

  return (
    <>
      <PageHeader
        title={t("users.title")}
        actions={<Button onClick={state.invite}><Icon name="add" />{t("users.invite")}</Button>}
      />
      <ErrorNote message={dialog ? null : action.error} />
      <LoadError error={users.error} />
      {users.isLoading || !users.data ? <Loading /> : <UsersTable users={users.data} onAction={state.start} />}
      {dialog?.kind === "form" ? (
        <UserFormDialog
          user={dialog.user}
          roles={roles.data ?? []}
          pending={action.pending}
          error={action.error}
          onOpenChange={state.closeDialog}
          onSubmit={(values) => state.submitForm(dialog.user, values)}
        />
      ) : null}
      {dialog?.kind === "disable" ? (
        <DisableUserDialog
          user={dialog.user}
          pending={action.pending}
          error={action.error}
          onOpenChange={state.closeDialog}
          onSubmit={(reason) => state.submitDisable(dialog.user, reason)}
        />
      ) : null}
      {link ? <ResetLinkDialog link={link} onClose={state.closeLink} /> : null}
    </>
  );
}
