"use client";

import { useQueryState } from "nuqs";
import { EmptyState, Loading, LoadError } from "@/components/shared/state-notes";
import { PageHeader } from "@/components/shared/page-header";
import { Select } from "@/components/ui/select";
import { t } from "@/lib/i18n";
import { usePages } from "@/features/reels/hooks/use-pages";
import { QueueCard } from "../components/queue-card";
import { useApprovalQueue } from "../hooks/use-approval-queue";

export function ApprovalsView() {
  const [pageId, setPageId] = useQueryState("page");
  const { pages } = usePages();
  const { data, error, mutate } = useApprovalQueue(pageId);

  return (
    <>
      <PageHeader title={t("approvals.title")} description={t("approvals.description")} />
      <label htmlFor="page-filter" className="mb-1 block text-sm font-medium">{t("reels.page")}</label>
      <Select id="page-filter" className="mb-4 max-w-xs" value={pageId ?? ""} onChange={(e) => setPageId(e.target.value || null)}>
        <option value="">{t("reels.all_pages")}</option>
        {pages.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
      </Select>
      {error ? <LoadError error={error} /> : !data ? <Loading /> : data.items.length === 0 ? (
        <EmptyState message={t("approvals.empty")} />
      ) : (
        <div className="flex flex-col gap-4">
          {data.items.map((reel) => <QueueCard key={reel.id} reel={reel} onChanged={() => mutate()} />)}
        </div>
      )}
    </>
  );
}
