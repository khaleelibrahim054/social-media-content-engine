import { EmptyState } from "@/components/shared/state-notes";
import { formatDateTime } from "@/lib/format";
import { t } from "@/lib/i18n";
import type { AuditEntry } from "@/services/types";

export function StatusTimeline({ entries, timezone }: { entries: AuditEntry[]; timezone: string }) {
  if (entries.length === 0) return <EmptyState message={t("reels.timeline.empty")} />;
  return (
    <ol className="flex flex-col gap-2 border-l-2 border-border pl-3 text-sm">
      {entries.map((entry) => (
        <li key={entry.id}>
          <p className="font-medium break-words">{entry.action}</p>
          <p className="text-xs text-muted-foreground">
            {formatDateTime(entry.createdAt, timezone)} · {entry.actorName ?? entry.actorKind}
          </p>
          {entry.reason ? <p className="break-words">{entry.reason}</p> : null}
        </li>
      ))}
    </ol>
  );
}
