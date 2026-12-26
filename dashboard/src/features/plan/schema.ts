import { z } from "zod";
import { LIMITS } from "@/constants/limits";
import { t } from "@/lib/i18n";

const text = z.string().max(LIMITS.planItemTextMaxLength, t("plan.text.too_long", { max: LIMITS.planItemTextMaxLength }));

export const planItemSchema = z.object({
  title: z.string().trim().min(1, t("plan.title.required")).max(255),
  goal: text,
  hook: text,
  topic: z.string().max(255),
  lengthSec: z.string().refine(
    (value) => /^\d+$/.test(value.trim()) && Number(value) >= LIMITS.reelLengthMinSec && Number(value) <= LIMITS.reelLengthMaxSec,
    t("plan.length.range", { min: LIMITS.reelLengthMinSec, max: LIMITS.reelLengthMaxSec }),
  ),
  scheduledAt: z.string(),
});

export type PlanItemValues = z.infer<typeof planItemSchema>;
