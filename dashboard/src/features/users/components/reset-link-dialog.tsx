"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Icon } from "@/components/ui/icon";
import { ROUTES } from "@/constants/routes";
import { formatDateTime } from "@/lib/format";
import { t } from "@/lib/i18n";
import type { ResetLink } from "@/services/types";

/** Shows the one-time link. The token lives only in this component's props; closing the dialog drops it. */
export function ResetLinkDialog({ link, onClose }: { link: ResetLink; onClose: () => void }) {
  const [copied, setCopied] = useState(false);
  // Mounted only after a click, so reading window here is safe (never during server render).
  const [url] = useState(() => `${window.location.origin}${ROUTES.resetPassword}?token=${encodeURIComponent(link.token)}`);

  const copy = async () => {
    await navigator.clipboard?.writeText(url);
    setCopied(true);
  };

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()} title={t("users.link.title")} description={t("users.link.warning", { name: link.user.name })}>
      <div className="flex flex-col gap-3">
        <code className="break-all rounded bg-black/5 p-2 text-xs" data-testid="reset-link">{url}</code>
        <p className="text-xs text-muted-foreground">{t("users.link.expires", { at: formatDateTime(link.expiresAt) })}</p>
        <div className="flex flex-wrap justify-end gap-2">
          <Button variant="outline" onClick={copy}><Icon name="copy" />{copied ? t("common.copied") : t("common.copy")}</Button>
          <Button onClick={onClose}>{t("common.done")}</Button>
        </div>
      </div>
    </Dialog>
  );
}
