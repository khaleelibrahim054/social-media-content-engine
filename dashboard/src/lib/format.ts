import { formatInTimeZone, fromZonedTime } from "date-fns-tz";
import { LIMITS } from "@/constants/limits";

export const DEFAULT_TIMEZONE = "Asia/Kolkata";
const DATE_TIME = "yyyy-MM-dd HH:mm";
const DATE = "yyyy-MM-dd";

/** `YYYY-MM-DD HH:mm` in the given IANA timezone (the page's own). */
export const formatDateTime = (iso: string, timezone: string = DEFAULT_TIMEZONE): string =>
  formatInTimeZone(new Date(iso), timezone, DATE_TIME);

export const formatDate = (iso: string, timezone: string = DEFAULT_TIMEZONE): string =>
  formatInTimeZone(new Date(iso), timezone, DATE);

/** A `YYYY-MM-DDTHH:mm` value from a datetime-local input, read in `timezone`, as a UTC ISO string. */
export const localInputToIso = (value: string, timezone: string = DEFAULT_TIMEZONE): string =>
  fromZonedTime(value, timezone).toISOString();

/** The inverse: a UTC ISO string as a datetime-local input value in `timezone`. */
export const isoToLocalInput = (iso: string, timezone: string = DEFAULT_TIMEZONE): string =>
  formatInTimeZone(new Date(iso), timezone, "yyyy-MM-dd'T'HH:mm");

export const formatPercent = (ratio: number | null): string => (ratio === null ? "—" : `${(ratio * 100).toFixed(1)}%`);
export const formatNumber = (value: number): string => value.toLocaleString("en-US");
export const pageCount = (total: number, size: number = LIMITS.pageSize): number => Math.max(1, Math.ceil(total / size));
