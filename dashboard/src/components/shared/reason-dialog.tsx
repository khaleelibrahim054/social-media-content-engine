"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/textarea";
import { LIMITS } from "@/constants/limits";
import { t } from "@/lib/i18n";
import { ErrorNote } from "./state-notes";

interface ReasonDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  label: string;
  submitLabel: string;
  maxLength?: number;
  pending?: boolean;
  error?: string | null;
  onSubmit: (text: string) => void;
}

/** A dialog with one required text box — drop reasons, change comments, regenerate reasons. */
export function ReasonDialog({ open, onOpenChange, title, label, submitLabel, maxLength = LIMITS.reasonMaxLength, pending, error, onSubmit }: ReasonDialogProps) {
  const [text, setText] = useState("");
  const trimmed = text.trim();
  return (
    <Dialog open={open} onOpenChange={onOpenChange} title={title}>
      <form
        className="flex flex-col gap-3"
        onSubmit={(event) => {
          event.preventDefault();
          if (trimmed) onSubmit(trimmed);
        }}
      >
        <label htmlFor="reason-text" className="text-sm font-medium">{label}</label>
        <Textarea id="reason-text" value={text} maxLength={maxLength} onChange={(event) => setText(event.target.value)} />
        <ErrorNote message={error} />
        <div className="flex justify-end gap-2">
          <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>{t("common.cancel")}</Button>
          <Button type="submit" disabled={!trimmed || pending}>{submitLabel}</Button>
        </div>
      </form>
    </Dialog>
  );
}
