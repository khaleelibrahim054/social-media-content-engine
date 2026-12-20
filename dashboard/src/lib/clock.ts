export interface Clock {
  now(): Date;
}

export const systemClock: Clock = { now: () => new Date() };

let current: Clock = systemClock;

export const setClock = (clock: Clock): void => {
  current = clock;
};

export const resetClock = (): void => {
  current = systemClock;
};

export const now = (): Date => current.now();
