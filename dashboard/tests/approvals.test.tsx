import "@testing-library/jest-dom/vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ReelActions } from "@/features/reels/components/reel-actions";
import * as reelsService from "@/services/reels-service";
import type { Reel } from "@/services/types";

let granted: string[] = [];
vi.mock("@/features/auth/hooks/use-me", () => ({
  useMe: () => ({ can: (p: string | null) => p === null || granted.includes(p) }),
}));
vi.mock("@/services/reels-service", () => ({
  approveReel: vi.fn(), commentReel: vi.fn(), dropReel: vi.fn(), retryReel: vi.fn(), regenerateReel: vi.fn(), rescheduleReel: vi.fn(),
}));

const reel: Reel = {
  id: "r1", pageId: "p1", pageName: "Page", title: "Title", status: "AWAITING_APPROVAL", scheduledAt: "2030-01-01T10:00:00Z",
  currentVersion: 3, approvedVersion: null, approvedAt: null, publishedAt: null, permalink: null, lastError: null, overdue: false,
};
const ALL = ["reels:approve", "reels:comment", "reels:reschedule", "reels:drop"];
const ok = { ok: true, data: reel } as const;

beforeEach(() => {
  vi.clearAllMocks();
  granted = ALL;
  for (const fn of [reelsService.approveReel, reelsService.commentReel, reelsService.dropReel]) vi.mocked(fn).mockResolvedValue(ok);
});

const setup = () => {
  const onDone = vi.fn();
  render(<ReelActions reel={reel} timezone="Asia/Kolkata" onDone={onDone} />);
  return onDone;
};

describe("ReelActions", () => {
  it("approves the current version", async () => {
    const onDone = setup();
    await userEvent.click(screen.getByRole("button", { name: "Approve" }));
    expect(reelsService.approveReel).toHaveBeenCalledWith("r1", 3);
    expect(onDone).toHaveBeenCalled();
  });

  it("requires a comment before requesting changes", async () => {
    setup();
    await userEvent.click(screen.getByRole("button", { name: "Request changes" }));
    const send = screen.getByRole("button", { name: "Send changes" });
    expect(send).toBeDisabled();
    await userEvent.type(screen.getByLabelText("What should change?"), "  shorter hook ");
    await userEvent.click(send);
    expect(reelsService.commentReel).toHaveBeenCalledWith("r1", 3, "shorter hook");
  });

  it("requires a reason before dropping", async () => {
    setup();
    await userEvent.click(screen.getByRole("button", { name: "Drop" }));
    const submit = screen.getByRole("button", { name: "Drop reel" });
    expect(submit).toBeDisabled();
    await userEvent.type(screen.getByLabelText("Why is this reel dropped?"), "off brand");
    await userEvent.click(submit);
    expect(reelsService.dropReel).toHaveBeenCalledWith("r1", "off brand");
  });

  it("shows the API error message", async () => {
    vi.mocked(reelsService.approveReel).mockResolvedValue({ ok: false, error: { status: 409, errorKey: "x", message: "Version changed." } });
    setup();
    await userEvent.click(screen.getByRole("button", { name: "Approve" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Version changed.");
  });

  it("hides buttons the user has no permission for", () => {
    granted = ["reels:reschedule"];
    setup();
    expect(screen.queryByRole("button", { name: "Approve" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Request changes" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Drop" })).toBeNull();
    expect(screen.getByRole("button", { name: "Reschedule" })).toBeInTheDocument();
  });
});
