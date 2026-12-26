"use client";

import { DndContext, KeyboardSensor, PointerSensor, useDroppable, useSensor, useSensors, type DragEndEvent } from "@dnd-kit/core";
import { formatInTimeZone } from "date-fns-tz";
import { WEEKDAY_KEYS } from "@/constants/enums";
import { cn } from "@/lib/utils";
import { t } from "@/lib/i18n";
import type { CalendarItem } from "@/services/types";
import { groupByDay } from "../lib/calendar-math";
import { CalendarItemBlock } from "./calendar-item";

interface DayCellProps {
  day: string;
  today: boolean;
  outside: boolean;
  items: readonly CalendarItem[];
  timezoneOf: (pageId: string) => string;
  canReschedule: boolean;
}

function DayCell({ day, today, outside, items, timezoneOf, canReschedule }: DayCellProps) {
  const { setNodeRef, isOver } = useDroppable({ id: day });
  const weekday = (new Date(`${day}T00:00:00Z`).getUTCDay() + 6) % 7;
  return (
    <section
      ref={setNodeRef}
      aria-label={day}
      className={cn("min-h-16 min-w-0 rounded-md border border-border bg-card p-1.5", outside && "bg-neutral-50 text-muted-foreground", isOver && "outline-2 outline-ring", today && "border-primary")}
    >
      <h3 className="mb-1 text-xs font-semibold">
        <span className="sm:hidden">{t(`weekday.${WEEKDAY_KEYS[weekday]}`)} </span>
        {formatInTimeZone(new Date(`${day}T00:00:00Z`), "UTC", "MM-dd")}
      </h3>
      <div className="flex flex-col gap-1">
        {items.map((item) => (
          <CalendarItemBlock key={item.reelId} item={item} timezone={timezoneOf(item.pageId)} canReschedule={canReschedule} />
        ))}
      </div>
    </section>
  );
}

interface CalendarGridProps {
  days: readonly string[];
  monthPrefix: string | null;
  today: string;
  items: readonly CalendarItem[];
  timezoneOf: (pageId: string) => string;
  canReschedule: boolean;
  onDragEnd: (event: DragEndEvent) => void;
}

export function CalendarGrid({ days, monthPrefix, today, items, timezoneOf, canReschedule, onDragEnd }: CalendarGridProps) {
  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 6 } }), useSensor(KeyboardSensor));
  const groups = groupByDay(items, timezoneOf);
  return (
    <DndContext sensors={sensors} onDragEnd={onDragEnd}>
      <div className="mb-1 hidden grid-cols-7 gap-1 text-xs font-medium sm:grid">
        {WEEKDAY_KEYS.map((key) => <span key={key} className="px-1">{t(`weekday.${key}`)}</span>)}
      </div>
      <div className="grid grid-cols-1 gap-1 sm:grid-cols-7">
        {days.map((day) => (
          <DayCell
            key={day}
            day={day}
            today={day === today}
            outside={monthPrefix !== null && !day.startsWith(monthPrefix)}
            items={groups.get(day) ?? []}
            timezoneOf={timezoneOf}
            canReschedule={canReschedule}
          />
        ))}
      </div>
    </DndContext>
  );
}
