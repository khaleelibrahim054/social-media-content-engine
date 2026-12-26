"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Icon } from "@/components/ui/icon";
import { PageHeader } from "@/components/shared/page-header";
import { ErrorNote, LoadError, Loading } from "@/components/shared/state-notes";
import { useAction } from "@/components/shared/use-action";
import { t } from "@/lib/i18n";
import { createRole, deleteRole, updateRole } from "@/services/admin-service";
import type { Role } from "@/services/types";
import { RoleFormDialog, type RoleFormValues } from "../components/role-form-dialog";
import { RolesTable } from "../components/roles-table";
import { usePermissionCatalogue, useRoles } from "../hooks/use-roles";

type Editing = { role: Role | null } | null;

export function RolesView() {
  const roles = useRoles();
  const catalogue = usePermissionCatalogue();
  const [editing, setEditing] = useState<Editing>(null);
  const action = useAction();

  const submit = async (values: RoleFormValues) => {
    const role = editing?.role;
    const result = await action.run(() => (role ? updateRole(role.id, values) : createRole(values)));
    if (!result.ok) return;
    setEditing(null);
    await roles.mutate();
  };

  const remove = async (role: Role) => {
    if (!window.confirm(t("roles.delete_confirm", { name: role.name }))) return;
    const result = await action.run(() => deleteRole(role.id));
    if (result.ok) await roles.mutate();
  };

  return (
    <>
      <PageHeader
        title={t("roles.title")}
        actions={<Button onClick={() => setEditing({ role: null })}><Icon name="add" />{t("roles.create")}</Button>}
      />
      <ErrorNote message={editing ? null : action.error} />
      <LoadError error={roles.error} />
      {roles.isLoading || !roles.data ? (
        <Loading />
      ) : (
        <RolesTable roles={roles.data} onEdit={(role) => setEditing({ role })} onDelete={remove} />
      )}
      {editing ? (
        <RoleFormDialog
          role={editing.role}
          catalogue={catalogue.data ?? []}
          pending={action.pending}
          error={action.error}
          onOpenChange={() => { setEditing(null); action.clearError(); }}
          onSubmit={submit}
        />
      ) : null}
    </>
  );
}
