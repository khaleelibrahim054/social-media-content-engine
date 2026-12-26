"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Icon } from "@/components/ui/icon";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { EmptyState, ErrorNote } from "@/components/shared/state-notes";
import { useAction } from "@/components/shared/use-action";
import { WEEKDAYS, WEEKDAY_KEYS } from "@/constants/enums";
import { t } from "@/lib/i18n";
import { createSlot, deleteSlot, updateSlot } from "@/services/pages-service";
import { useSlots } from "../hooks/use-pages";

const DEFAULT_TIME = "09:00";
const hhmm = (value: string) => value.slice(0, 5);
const dayLabel = (weekday: number) => t(`weekday.${WEEKDAY_KEYS[weekday]}`);

export function SlotsStep({ pageId, canManage }: { pageId: string; canManage: boolean }) {
  const { slots, refresh } = useSlots(pageId);
  const action = useAction();
  const [weekday, setWeekday] = useState(0);
  const [time, setTime] = useState(DEFAULT_TIME);

  const add = async () => {
    const result = await action.run(() => createSlot(pageId, { weekday, localTime: time, active: true }));
    if (result.ok) await refresh();
  };
  const toggle = async (id: string, slotWeekday: number, localTime: string, active: boolean) => {
    const result = await action.run(() => updateSlot(pageId, id, { weekday: slotWeekday, localTime: hhmm(localTime), active }));
    if (result.ok) await refresh();
  };
  const remove = async (id: string) => {
    const result = await action.run(() => deleteSlot(pageId, id));
    if (result.ok) await refresh();
  };

  return (
    <>
      {slots.length === 0 ? <EmptyState message={t("pages.slots.empty")} /> : (
        <ul className="flex flex-col gap-2">
          {slots.map((slot) => (
            <li key={slot.id} className="flex flex-wrap items-center gap-3 rounded-md border border-border p-2 text-sm">
              <span className="min-w-28 font-medium">{dayLabel(slot.weekday)}</span>
              <span>{hhmm(slot.localTime)}</span>
              <label className="flex items-center gap-1">
                <input type="checkbox" checked={slot.active} disabled={!canManage} onChange={(event) => toggle(slot.id, slot.weekday, slot.localTime, event.target.checked)} />
                {t("pages.slots.active")}
              </label>
              {canManage ? (
                <Button type="button" variant="ghost" size="sm" aria-label={t("pages.slots.delete")} onClick={() => remove(slot.id)}>
                  <Icon name="delete" />
                </Button>
              ) : null}
            </li>
          ))}
        </ul>
      )}
      {canManage ? (
        <div className="flex flex-wrap items-end gap-2">
          <div className="flex flex-col gap-1">
            <label htmlFor="slot-weekday" className="text-sm font-medium">{t("pages.slots.weekday")}</label>
            <Select id="slot-weekday" value={weekday} onChange={(event) => setWeekday(Number(event.target.value))}>
              {WEEKDAYS.map((day) => <option key={day} value={day}>{dayLabel(day)}</option>)}
            </Select>
          </div>
          <div className="flex flex-col gap-1">
            <label htmlFor="slot-time" className="text-sm font-medium">{t("pages.slots.time")}</label>
            <Input id="slot-time" type="time" value={time} onChange={(event) => setTime(event.target.value)} />
          </div>
          <Button type="button" variant="outline" disabled={action.pending || !time} onClick={add}>
            <Icon name="add" />
            {t("pages.slots.add")}
          </Button>
        </div>
      ) : null}
      <ErrorNote message={action.error} />
    </>
  );
}
