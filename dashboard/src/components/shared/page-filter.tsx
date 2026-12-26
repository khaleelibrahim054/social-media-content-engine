"use client";

import { Select } from "@/components/ui/select";
import { t } from "@/lib/i18n";
import type { Page } from "@/services/types";

interface PageFilterProps {
  pages: readonly Page[];
  value: string | null;
  onChange: (pageId: string | null) => void;
  allowAll?: boolean;
}

/** Page picker — a page is always picked from the list, never typed. */
export function PageFilter({ pages, value, onChange, allowAll = true }: PageFilterProps) {
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor="page-filter" className="text-xs font-medium">{t("filters.page")}</label>
      <Select id="page-filter" value={value ?? ""} onChange={(event) => onChange(event.target.value || null)} className="min-w-44">
        {allowAll ? <option value="">{t("filters.all_pages")}</option> : null}
        {pages.map((page) => <option key={page.id} value={page.id}>{page.name}</option>)}
      </Select>
    </div>
  );
}
