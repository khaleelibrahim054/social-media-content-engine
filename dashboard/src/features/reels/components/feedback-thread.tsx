import { EmptyState } from "@/components/shared/state-notes";
import { formatDateTime } from "@/lib/format";
import { t } from "@/lib/i18n";
import type { Feedback } from "@/services/types";

export function FeedbackThread({ feedback, timezone }: { feedback: Feedback[]; timezone: string }) {
  if (feedback.length === 0) return <EmptyState message={t("reels.feedback.empty")} />;
  return (
    <ul className="flex flex-col gap-2">
      {feedback.map((item) => (
        <li key={item.id} className="rounded-md border border-border bg-card p-3 text-sm">
          <p className="text-xs text-muted-foreground">
            {formatDateTime(item.createdAt, timezone)} · {t(`enum.feedback_source.${item.source.toLowerCase()}`)} · {t("reels.version_n", { n: item.version })}
            {item.appliedInVersion ? ` · ${t("reels.feedback.applied", { n: item.appliedInVersion })}` : ` · ${t("reels.feedback.pending")}`}
          </p>
          <p className="whitespace-pre-wrap">{item.comment}</p>
        </li>
      ))}
    </ul>
  );
}
