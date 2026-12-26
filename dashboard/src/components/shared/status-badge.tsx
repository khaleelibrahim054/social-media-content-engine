import { Badge, type BadgeTone } from "@/components/ui/badge";
import { t } from "@/lib/i18n";
import { REEL_STATUS_LABELS, REEL_STATUS_TONES } from "@/constants/enums";
import type { ReelStatus } from "@/services/types";

export function StatusBadge({ status }: { status: ReelStatus }) {
  const tone: BadgeTone = REEL_STATUS_TONES[status];
  return <Badge tone={tone}>{t(REEL_STATUS_LABELS[status])}</Badge>;
}
