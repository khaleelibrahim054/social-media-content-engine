import "@testing-library/jest-dom/vitest";
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { CalendarGrid } from "@/features/calendar/components/calendar-grid";
import { daysOf, handleDragEnd, rangeOf, rescheduleTarget } from "@/features/calendar/lib/calendar-math";
import { groupUpcoming } from "@/features/overview/lib/overview-math";
import { buildTrend } from "@/lib/metrics-trend";
import type { CalendarItem, ReelMetrics } from "@/services/types";

vi.mock("next/navigation", () => ({ useRouter: () => ({ replace: vi.fn() }) }));

const KOLKATA = "Asia/Kolkata";
const item = (over: Partial<CalendarItem> = {}): CalendarItem => ({
  reelId: "reel-1", pageId: "page-1", pageName: "Alpha", title: "Onam tips", status: "APPROVED",
  scheduledAt: "2026-01-05T12:30:00.000Z", // 18:00 in Kolkata, Monday
  ...over,
});

describe("calendar drag → reschedule", () => {
  it("keeps the local time and returns a UTC ISO string for the dropped day", () => {
    const request = handleDragEnd({ active: { id: "reel-1" }, over: { id: "2026-01-07" } }, [item()], () => KOLKATA);
    expect(request).toEqual({ reelId: "reel-1", scheduledAt: "2026-01-07T12:30:00.000Z" });
  });

  it("does nothing when dropped on the same day, outside a day or for locked reels", () => {
    const items = [item(), item({ reelId: "reel-2", status: "PUBLISHED" })];
    expect(handleDragEnd({ active: { id: "reel-1" }, over: { id: "2026-01-05" } }, items, () => KOLKATA)).toBeNull();
    expect(handleDragEnd({ active: { id: "reel-1" }, over: null }, items, () => KOLKATA)).toBeNull();
    expect(handleDragEnd({ active: { id: "reel-2" }, over: { id: "2026-01-08" } }, items, () => KOLKATA)).toBeNull();
  });

  it("uses the reel's own page timezone near midnight", () => {
    const late = item({ scheduledAt: "2026-01-05T18:45:00.000Z" }); // 00:15 Tuesday in Kolkata
    expect(rescheduleTarget(late, "2026-01-10", KOLKATA)?.scheduledAt).toBe("2026-01-09T18:45:00.000Z");
  });
});

describe("calendar grid", () => {
  const days = daysOf("week", "2026-01-07");
  const renderGrid = (canReschedule: boolean) =>
    render(
      <CalendarGrid days={days} monthPrefix={null} today="2026-01-07" items={[item()]} timezoneOf={() => KOLKATA}
        canReschedule={canReschedule} onDragEnd={vi.fn()} />,
    );

  it("lays out Monday to Sunday and opens reels in a new tab", () => {
    expect(days[0]).toBe("2026-01-05");
    expect(days[6]).toBe("2026-01-11");
    renderGrid(true);
    const link = screen.getByRole("link", { name: /Onam tips/ });
    expect(link).toHaveAttribute("target", "_blank");
    expect(link).toHaveAttribute("href", "/reels/reel-1");
    expect(screen.getByRole("button", { name: /Onam tips/ })).toBeInTheDocument();
  });

  it("offers no drag handle without the reschedule permission", () => {
    renderGrid(false);
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("asks the API for the whole visible range in UTC", () => {
    expect(rangeOf(days, KOLKATA)).toEqual({ from: "2026-01-04T18:30:00.000Z", to: "2026-01-11T18:30:00.000Z" });
  });
});

describe("overview derived numbers", () => {
  it("groups upcoming reels per page and skips dropped ones", () => {
    const groups = groupUpcoming([
      item({ reelId: "b", pageId: "p2", pageName: "Beta" }),
      item({ reelId: "a2", scheduledAt: "2026-01-06T12:30:00.000Z" }),
      item({ reelId: "a1" }),
      item({ reelId: "x", status: "DROPPED" }),
    ]);
    expect(groups.map((g) => g.pageName)).toEqual(["Alpha", "Beta"]);
    expect(groups[0].items.map((i) => i.reelId)).toEqual(["a1", "a2"]);
  });

  it("sums the last cumulative snapshot per reel for each day", () => {
    const snap = (takenAt: string, views: number, reach: number) =>
      ({ takenAt, views, reach, likes: 0, comments: 0, shares: 0, saved: 0, reelsSkipRate: null });
    const reel = { reelId: "r", pageId: "p", title: "t", permalink: null, publishedAt: "2026-01-01T00:00:00Z", latest: null, engagementRate: null,
      series: [snap("2026-01-01T06:00:00Z", 10, 8), snap("2026-01-02T06:00:00Z", 30, 20)] } satisfies ReelMetrics;
    const trend = buildTrend([reel], ["2025-12-31", "2026-01-01", "2026-01-02", "2026-01-03"], "UTC");
    expect(trend.map((p) => p.views)).toEqual([0, 10, 30, 30]);
    expect(trend[3].reach).toBe(20);
  });
});
