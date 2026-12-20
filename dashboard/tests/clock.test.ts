import { now, resetClock, setClock } from "@/lib/clock";

describe("clock", () => {
  afterEach(resetClock);

  it("can be swapped", () => {
    const fixed = new Date("2026-01-02T03:04:05Z");
    setClock({ now: () => fixed });
    expect(now()).toBe(fixed);
  });
});
