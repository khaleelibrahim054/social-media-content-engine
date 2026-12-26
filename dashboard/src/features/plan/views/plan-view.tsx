"use client";

import { useQueryState } from "nuqs";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Icon } from "@/components/ui/icon";
import { Select } from "@/components/ui/select";
import { PageHeader } from "@/components/shared/page-header";
import { ErrorNote, Loading, LoadError } from "@/components/shared/state-notes";
import { useAction } from "@/components/shared/use-action";
import { useMe } from "@/features/auth/hooks/use-me";
import { usePages } from "@/features/pages/hooks/use-pages";
import { PERMISSIONS } from "@/constants/permissions";
import { DEFAULT_TIMEZONE } from "@/lib/format";
import { t } from "@/lib/i18n";
import { createPlanItem, deletePlanItem, generatePlan, updatePlanItem } from "@/services/pages-service";
import type { PlanItem, PlanItemWrite } from "@/services/types";
import { PlanItemDialog } from "../components/plan-item-dialog";
import { PlanTable } from "../components/plan-table";
import { usePlanItems } from "../hooks/use-plan";

const toWrite = (item: PlanItem, scheduledAt: string | null): PlanItemWrite => ({
  title: item.title, goal: item.goal, hook: item.hook, topic: item.topic, lengthSec: item.lengthSec, scheduledAt,
});

export function PlanView() {
  const { can } = useMe();
  const canManage = can(PERMISSIONS.plansManage);
  const { pages, error: pagesError } = usePages();
  const [pageParam, setPageParam] = useQueryState("page");
  const pageId = pageParam ?? pages[0]?.id ?? null;
  const page = pages.find((candidate) => candidate.id === pageId);
  const { items, error, isLoading, refresh } = usePlanItems(pageId);
  const action = useAction();
  const [editing, setEditing] = useState<PlanItem | "new" | null>(null);

  const done = async (ok: boolean) => {
    if (ok) await refresh();
    return ok;
  };
  const save = async (body: PlanItemWrite) => {
    if (!pageId || !editing) return;
    const target = editing === "new" ? null : editing;
    const result = await action.run(() => (target ? updatePlanItem(target.id, body) : createPlanItem(pageId, body)));
    if (await done(result.ok)) setEditing(null);
  };
  const move = async (index: number, direction: -1 | 1) => {
    const a = items[index];
    const b = items[index + direction];
    const first = await action.run(() => updatePlanItem(a.id, toWrite(a, b.scheduledAt)));
    if (!first.ok) return;
    await done((await action.run(() => updatePlanItem(b.id, toWrite(b, a.scheduledAt)))).ok);
  };

  return (
    <>
      <PageHeader
        title={t("plan.page_title")}
        actions={canManage && pageId ? (
          <>
            <Button variant="outline" onClick={() => setEditing("new")}><Icon name="add" />{t("plan.add")}</Button>
            <Button disabled={action.pending} onClick={async () => void (await done((await action.run(() => generatePlan(pageId))).ok))}>
              <Icon name="generate" />{t("plan.generate")}
            </Button>
          </>
        ) : null}
      />
      <LoadError error={pagesError ?? error} />
      <div className="mb-4 max-w-sm">
        <label htmlFor="plan-page" className="mb-1 block text-sm font-medium">{t("plan.page")}</label>
        <Select id="plan-page" value={pageId ?? ""} onChange={(event) => void setPageParam(event.target.value)}>
          {pages.map((candidate) => <option key={candidate.id} value={candidate.id}>{candidate.name}</option>)}
        </Select>
      </div>
      <ErrorNote message={action.error} />
      {isLoading ? <Loading /> : (
        <PlanTable
          items={items}
          timezone={page?.timezone ?? DEFAULT_TIMEZONE}
          canManage={canManage}
          onEdit={setEditing}
          onDelete={async (item) => void (await done((await action.run(() => deletePlanItem(item.id))).ok))}
          onMove={move}
        />
      )}
      {editing ? (
        <PlanItemDialog
          key={editing === "new" ? "new" : editing.id}
          open
          onOpenChange={(open) => !open && setEditing(null)}
          item={editing === "new" ? null : editing}
          timezone={page?.timezone ?? DEFAULT_TIMEZONE}
          pending={action.pending}
          error={action.error}
          onSubmit={save}
        />
      ) : null}
    </>
  );
}
