"use client";

import { Button } from "@/components/ui/button";
import { Icon } from "@/components/ui/icon";
import { PageFilter } from "@/components/shared/page-filter";
import { t } from "@/lib/i18n";
import type { Page } from "@/services/types";
import type { CalendarMode } from "../lib/calendar-math";

interface CalendarToolbarProps {
  pages: readonly Page[];
  pageId: string | null;
  mode: CalendarMode;
  label: string;
  onPage: (pageId: string | null) => void;
  onMode: (mode: CalendarMode) => void;
  onStep: (direction: 1 | -1) => void;
  onToday: () => void;
}

export function CalendarToolbar({ pages, pageId, mode, label, onPage, onMode, onStep, onToday }: CalendarToolbarProps) {
  return (
    <div className="mb-3 flex flex-wrap items-end gap-3">
      <PageFilter pages={pages} value={pageId} onChange={onPage} />
      <div role="group" aria-label={t("calendar.mode")} className="flex gap-1">
        {(["week", "month"] as const).map((value) => (
          <Button key={value} size="sm" variant={mode === value ? "default" : "outline"} aria-pressed={mode === value} onClick={() => onMode(value)}>
            {t(`calendar.mode.${value}`)}
          </Button>
        ))}
      </div>
      <div className="flex items-center gap-1">
        <Button size="sm" variant="outline" aria-label={t("calendar.previous")} onClick={() => onStep(-1)}><Icon name="previous" /></Button>
        <Button size="sm" variant="outline" onClick={onToday}>{t("calendar.today")}</Button>
        <Button size="sm" variant="outline" aria-label={t("calendar.next")} onClick={() => onStep(1)}><Icon name="next" /></Button>
      </div>
      <p className="text-sm font-medium" aria-live="polite">{label}</p>
    </div>
  );
}
