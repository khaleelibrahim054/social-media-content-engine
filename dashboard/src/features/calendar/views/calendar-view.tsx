"use client";

import { parseAsString, parseAsStringLiteral, useQueryState } from "nuqs";
import type { DragEndEvent } from "@dnd-kit/core";
import { PageHeader } from "@/components/shared/page-header";
import { ErrorNote, LoadError, Loading } from "@/components/shared/state-notes";
import { usePageOptions } from "@/features/calendar/hooks/use-page-options";
import { useMe } from "@/features/auth/hooks/use-me";
import { PERMISSIONS } from "@/constants/permissions";
import { now } from "@/lib/clock";
import { t } from "@/lib/i18n";
import { CalendarGrid } from "../components/calendar-grid";
import { CalendarToolbar } from "../components/calendar-toolbar";
import { useCalendar } from "../hooks/use-calendar";
import { daysOf, handleDragEnd, rangeOf, stepCursor, todayKey, type CalendarMode } from "../lib/calendar-math";

const MODES = ["week", "month"] as const;

export function CalendarView() {
  const [pageId, setPageId] = useQueryState("page", parseAsString);
  const [mode, setMode] = useQueryState("view", parseAsStringLiteral(MODES).withDefault("week"));
  const [date, setDate] = useQueryState("date", parseAsString);
  const { can } = useMe();
  const { pages, error: pagesError, timezoneOf } = usePageOptions();

  const zone = timezoneOf(pageId);
  const today = todayKey(now(), zone);
  const cursor = date && /^\d{4}-\d{2}-\d{2}$/.test(date) && !Number.isNaN(Date.parse(date)) ? date : today;
  const days = daysOf(mode as CalendarMode, cursor);
  const range = rangeOf(days, zone);
  const calendar = useCalendar(range.from, range.to, pageId);
  const itemZone = (itemPageId: string) => (pageId ? zone : timezoneOf(itemPageId));

  const onDragEnd = (event: DragEndEvent) => {
    const request = handleDragEnd(event, calendar.items, itemZone);
    if (request) void calendar.reschedule(request);
  };

  return (
    <>
      <PageHeader title={t("calendar.title")} description={t("calendar.description")} />
      <CalendarToolbar
        pages={pages}
        pageId={pageId}
        mode={mode}
        label={mode === "week" ? `${days[0]} – ${days[6]}` : cursor.slice(0, 7)}
        onPage={setPageId}
        onMode={setMode}
        onStep={(direction) => setDate(stepCursor(mode, cursor, direction))}
        onToday={() => setDate(null)}
      />
      <LoadError error={calendar.error ?? pagesError} />
      <ErrorNote message={calendar.actionError} />
      {calendar.isLoading ? <Loading /> : null}
      <CalendarGrid
        days={days}
        monthPrefix={mode === "month" ? cursor.slice(0, 7) : null}
        today={today}
        items={calendar.items}
        timezoneOf={itemZone}
        canReschedule={can(PERMISSIONS.reelsReschedule) && !calendar.pending}
        onDragEnd={onDragEnd}
      />
    </>
  );
}
