"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/textarea";
import { ErrorNote } from "@/components/shared/state-notes";
import { LIMITS } from "@/constants/limits";
import { t } from "@/lib/i18n";
import type { User } from "@/services/types";

interface DisableUserDialogProps {
  user: User;
  pending: boolean;
  error: string | null;
  onOpenChange: (open: boolean) => void;
  onSubmit: (reason: string | null) => void;
}

export function DisableUserDialog({ user, pending, error, onOpenChange, onSubmit }: DisableUserDialogProps) {
  const [reason, setReason] = useState("");
  return (
    <Dialog open onOpenChange={onOpenChange} title={t("users.disable_title", { name: user.name })}>
      <form className="flex flex-col gap-3" onSubmit={(e) => { e.preventDefault(); onSubmit(reason.trim() || null); }}>
        <label htmlFor="disable-reason" className="text-sm font-medium">{t("users.disable_reason")}</label>
        <Textarea id="disable-reason" maxLength={LIMITS.reasonMaxLength} value={reason} onChange={(e) => setReason(e.target.value)} />
        <ErrorNote message={error} />
        <div className="flex justify-end gap-2">
          <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>{t("common.cancel")}</Button>
          <Button type="submit" disabled={pending}>{t("users.disable")}</Button>
        </div>
      </form>
    </Dialog>
  );
}
