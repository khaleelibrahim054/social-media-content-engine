"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { ErrorNote } from "@/components/shared/state-notes";
import { isoToLocalInput } from "@/lib/format";
import { t } from "@/lib/i18n";

interface RescheduleDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  scheduledAt: string;
  timezone: string;
  pending: boolean;
  error: string | null;
  onPick: (localValue: string) => void;
  onNextSlot: () => void;
}

export function RescheduleDialog({ open, onOpenChange, scheduledAt, timezone, pending, error, onPick, onNextSlot }: RescheduleDialogProps) {
  const [value, setValue] = useState(() => isoToLocalInput(scheduledAt, timezone));
  return (
    <Dialog open={open} onOpenChange={onOpenChange} title={t("reels.reschedule.title")}>
      <form
        className="flex flex-col gap-3"
        onSubmit={(event) => {
          event.preventDefault();
          if (value) onPick(value);
        }}
      >
        <label htmlFor="reschedule-at" className="text-sm font-medium">{t("reels.reschedule.when", { timezone })}</label>
        <Input id="reschedule-at" type="datetime-local" value={value} onChange={(event) => setValue(event.target.value)} />
        <ErrorNote message={error} />
        <div className="flex flex-wrap justify-end gap-2">
          <Button type="button" variant="outline" disabled={pending} onClick={onNextSlot}>{t("reels.reschedule.next_slot")}</Button>
          <Button type="submit" disabled={pending || !value}>{t("reels.reschedule.submit")}</Button>
        </div>
      </form>
    </Dialog>
  );
}
