"use client";

import Link from "next/link";
import { useDraggable } from "@dnd-kit/core";
import { Icon } from "@/components/ui/icon";
import { REEL_STATUS_BLOCK, REEL_STATUS_LABELS } from "@/constants/enums";
import { ROUTES } from "@/constants/routes";
import { cn } from "@/lib/utils";
import { t } from "@/lib/i18n";
import type { CalendarItem as Item } from "@/services/types";
import { LOCKED_STATUSES, timeOfItem } from "../lib/calendar-math";

interface CalendarItemProps {
  item: Item;
  timezone: string;
  canReschedule: boolean;
}

/** One reel block. The title opens the reel in a new tab; only the grip handle drags. */
export function CalendarItemBlock({ item, timezone, canReschedule }: CalendarItemProps) {
  const draggable = canReschedule && !LOCKED_STATUSES.includes(item.status);
  const { attributes, listeners, setNodeRef, transform, isDragging } = useDraggable({ id: item.reelId, disabled: !draggable });
  const style = transform ? { transform: `translate3d(${transform.x}px, ${transform.y}px, 0)` } : undefined;

  return (
    <div
      ref={setNodeRef}
      style={style}
      className={cn("flex items-start gap-1 rounded border px-1 py-1 text-xs", REEL_STATUS_BLOCK[item.status], isDragging && "z-20 opacity-80 shadow-md")}
    >
      {draggable ? (
        <button type="button" aria-label={t("calendar.drag", { title: item.title })} className="mt-0.5 cursor-grab touch-none" {...attributes} {...listeners}>
          <Icon name="drag" size={14} />
        </button>
      ) : null}
      <Link href={ROUTES.reel(item.reelId)} target="_blank" rel="noopener" className="min-w-0 flex-1 underline-offset-2 hover:underline">
        <span className="block font-medium">{timeOfItem(item, timezone)}</span>
        <span className="block break-words">{item.title}</span>
        <span className="block opacity-90">{item.pageName} · {t(REEL_STATUS_LABELS[item.status])}</span>
      </Link>
    </div>
  );
}
