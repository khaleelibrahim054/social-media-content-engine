import Link from "next/link";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { StatusBadge } from "@/components/shared/status-badge";
import { EmptyState } from "@/components/shared/state-notes";
import { ROUTES } from "@/constants/routes";
import { formatDateTime } from "@/lib/format";
import { t } from "@/lib/i18n";
import type { CalendarItem } from "@/services/types";
import { groupUpcoming } from "../lib/overview-math";

interface UpcomingListProps {
  items: readonly CalendarItem[];
  timezoneOf: (pageId: string) => string;
}

export function UpcomingList({ items, timezoneOf }: UpcomingListProps) {
  const groups = groupUpcoming(items);
  if (groups.length === 0) return <EmptyState message={t("overview.upcoming.empty")} />;
  return (
    <div className="grid gap-3 md:grid-cols-2">
      {groups.map((group) => (
        <Card key={group.pageId}>
          <CardHeader><CardTitle className="text-base">{group.pageName}</CardTitle></CardHeader>
          <CardContent>
            <ul className="flex flex-col gap-2 text-sm">
              {group.items.map((item) => (
                <li key={item.reelId} className="flex flex-wrap items-center justify-between gap-2">
                  <span className="min-w-0 break-words">
                    <time dateTime={item.scheduledAt}>{formatDateTime(item.scheduledAt, timezoneOf(item.pageId))}</time>{" "}
                    <Link className="underline" href={ROUTES.reel(item.reelId)}>{item.title}</Link>
                  </span>
                  <StatusBadge status={item.status} />
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
