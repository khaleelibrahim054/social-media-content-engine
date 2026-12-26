export const LIMITS = {
  passwordMaxLength: 256,
  emailMaxLength: 254,
  nameMaxLength: 120,
  commentMaxLength: 2000,
  reasonMaxLength: 500,
  pageSize: 50,
  pageSizeMax: 200,
  textLongMaxLength: 1000,
  hashtagMaxCount: 15,
  reelLengthMinSec: 5,
  reelLengthMaxSec: 90,
  planItemTextMaxLength: 1000,
  slugPattern: "^[a-z0-9]+(?:-[a-z0-9]+)*$",
  searchDebounceMs: 300,
} as const;

/** Ranges the API enforces on runtime settings (api/src/reels/domain/runtime_settings.py). */
export const SETTINGS_RANGES = {
  generateLeadHours: { min: 1, max: 240 },
  remindBeforeHours: { min: 1, max: 240 },
  minPlannedAhead: { min: 0, max: 60 },
  planWeekday: { min: 0, max: 6 },
  planHorizonDays: { min: 1, max: 90 },
  metricsIntervalHours: { min: 1, max: 168 },
  metricsWindowDays: { min: 1, max: 365 },
  scenePaddingSec: { min: 0, max: 5 },
} as const;
