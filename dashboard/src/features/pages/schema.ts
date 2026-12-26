import { z } from "zod";
import { LIMITS } from "@/constants/limits";
import { t } from "@/lib/i18n";

const HEX = /^#[0-9a-fA-F]{6}$/;
const SLUG = new RegExp(LIMITS.slugPattern);

export const splitLines = (value: string): string[] => value.split("\n").map((line) => line.trim()).filter(Boolean);
export const splitTags = (value: string): string[] => value.split(/[\s,]+/).map((tag) => tag.trim()).filter(Boolean);

const lengthField = z.string().refine(
  (value) => /^\d+$/.test(value.trim()) && Number(value) >= LIMITS.reelLengthMinSec && Number(value) <= LIMITS.reelLengthMaxSec,
  t("pages.length.range", { min: LIMITS.reelLengthMinSec, max: LIMITS.reelLengthMaxSec }),
);
const longText = z.string().max(LIMITS.textLongMaxLength, t("pages.text.too_long", { max: LIMITS.textLongMaxLength }));

export const pageFormSchema = z
  .object({
    name: z.string().trim().min(1, t("pages.name.required")).max(LIMITS.nameMaxLength, t("pages.name.too_long")),
    slug: z.string().trim().min(1, t("pages.slug.required")).max(LIMITS.nameMaxLength).regex(SLUG, t("pages.slug.invalid")),
    timezone: z.string().min(1, t("pages.timezone.required")),
    active: z.boolean(),
    about: longText,
    audience: longText,
    tone: longText,
    cta: longText,
    allowManglishWords: z.boolean(),
    contentPillars: z.string(),
    doNot: z.string(),
    hashtagsBase: z.string().refine((value) => splitTags(value).length <= LIMITS.hashtagMaxCount, t("pages.hashtags.too_many", { max: LIMITS.hashtagMaxCount })),
    lengthMin: lengthField,
    lengthMax: lengthField,
    primary: z.string().regex(HEX, t("pages.colour.invalid")),
    secondary: z.string().regex(HEX, t("pages.colour.invalid")),
    font: z.string().min(1, t("pages.font.required")),
    voiceName: z.string().min(1, t("pages.voice.required")),
    voiceEmotion: z.string().min(1, t("pages.emotion.required")),
    igUserId: z.string(),
    igAccessToken: z.string(),
    igTokenExpiresAt: z.string(),
    telegramChatId: z.string().refine((value) => value.trim() === "" || /^-?\d+$/.test(value.trim()), t("pages.telegram.invalid")),
  })
  .refine((values) => Number(values.lengthMin) <= Number(values.lengthMax), {
    path: ["lengthMax"],
    message: t("pages.length.order"),
  });

export type PageFormValues = z.infer<typeof pageFormSchema>;

export const STEP_FIELDS = {
  basics: ["name", "slug", "timezone", "active"],
  profile: ["about", "audience", "tone", "cta", "contentPillars", "doNot", "hashtagsBase", "lengthMin", "lengthMax"],
  brand: ["primary", "secondary", "font", "voiceName", "voiceEmotion"],
  connections: ["igUserId", "igAccessToken", "igTokenExpiresAt", "telegramChatId"],
} as const satisfies Record<string, readonly (keyof PageFormValues)[]>;
