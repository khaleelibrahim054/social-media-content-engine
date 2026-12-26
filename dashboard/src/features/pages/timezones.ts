import { DEFAULT_TIMEZONE } from "@/lib/format";

/** All IANA zones the runtime knows; falls back to the default zone when the list API is missing. */
export const timezoneOptions = (current: string): string[] => {
  const supported = (Intl as unknown as { supportedValuesOf?: (key: string) => string[] }).supportedValuesOf;
  const zones = supported ? supported("timeZone") : [DEFAULT_TIMEZONE];
  const all = zones.includes(DEFAULT_TIMEZONE) ? zones : [DEFAULT_TIMEZONE, ...zones];
  return current && !all.includes(current) ? [current, ...all] : all;
};
