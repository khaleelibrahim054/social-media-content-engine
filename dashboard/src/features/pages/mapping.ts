import { BRAND_FONTS } from "@/constants/enums";
import { DEFAULT_TIMEZONE, isoToLocalInput, localInputToIso } from "@/lib/format";
import type { Page, PageWrite } from "@/services/types";
import { splitLines, splitTags, type PageFormValues } from "./schema";

export const DEFAULT_BRAND = { primary: "#1D4ED8", secondary: "#FEF3C7" } as const;
export const DEFAULT_LENGTH = { min: 15, max: 45 } as const;

export const emptyFormValues = (): PageFormValues => ({
  name: "", slug: "", timezone: DEFAULT_TIMEZONE, active: true, about: "", audience: "", tone: "", cta: "",
  allowManglishWords: true, contentPillars: "", doNot: "", hashtagsBase: "",
  lengthMin: String(DEFAULT_LENGTH.min), lengthMax: String(DEFAULT_LENGTH.max),
  primary: DEFAULT_BRAND.primary, secondary: DEFAULT_BRAND.secondary, font: BRAND_FONTS[0], voiceName: "", voiceEmotion: "",
  igUserId: "", igAccessToken: "", igTokenExpiresAt: "", telegramChatId: "",
});

export const pageToFormValues = (page: Page): PageFormValues => ({
  name: page.name, slug: page.slug, timezone: page.timezone, active: page.active,
  about: page.profile.about, audience: page.profile.audience, tone: page.profile.tone, cta: page.profile.cta,
  allowManglishWords: page.profile.allowManglishWords,
  contentPillars: page.profile.contentPillars.join("\n"), doNot: page.profile.doNot.join("\n"),
  hashtagsBase: page.profile.hashtagsBase.join(" "),
  lengthMin: String(page.profile.reelLengthSec.min), lengthMax: String(page.profile.reelLengthSec.max),
  primary: page.profile.brand.primary, secondary: page.profile.brand.secondary, font: page.profile.brand.font,
  voiceName: page.profile.voice.name, voiceEmotion: page.profile.voice.defaultEmotion,
  igUserId: page.igUserId ?? "", igAccessToken: "",
  igTokenExpiresAt: page.igTokenExpiresAt ? isoToLocalInput(page.igTokenExpiresAt, page.timezone) : "",
  telegramChatId: page.telegramChatId === null ? "" : String(page.telegramChatId),
});

/** Builds the API payload. Assets and the voice style are kept from the stored page; an empty token keeps the stored one. */
export const toPageWrite = (values: PageFormValues, existing?: Page): PageWrite => ({
  name: values.name.trim(),
  slug: values.slug.trim(),
  timezone: values.timezone,
  active: values.active,
  profile: {
    about: values.about, audience: values.audience, tone: values.tone, allowManglishWords: values.allowManglishWords,
    brand: { primary: values.primary, secondary: values.secondary, font: values.font },
    voice: { name: values.voiceName, defaultEmotion: values.voiceEmotion, style: existing?.profile.voice.style ?? null },
    cta: values.cta, contentPillars: splitLines(values.contentPillars), doNot: splitLines(values.doNot),
    hashtagsBase: splitTags(values.hashtagsBase),
    reelLengthSec: { min: Number(values.lengthMin), max: Number(values.lengthMax) },
    assets: existing?.profile.assets ?? [],
  },
  igUserId: values.igUserId.trim() || null,
  igAccessToken: values.igAccessToken.trim() || null,
  igTokenExpiresAt: values.igTokenExpiresAt ? localInputToIso(values.igTokenExpiresAt, values.timezone) : null,
  telegramChatId: values.telegramChatId.trim() === "" ? null : Number(values.telegramChatId),
});
