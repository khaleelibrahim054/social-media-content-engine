import "@testing-library/jest-dom/vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { NuqsTestingAdapter } from "nuqs/adapters/testing";
import { SWRConfig } from "swr";
import { PlanView } from "@/features/plan/views/plan-view";

const generatePlan = vi.fn();
let allowed = true;
vi.mock("@/services/pages-service", () => ({
  generatePlan: (...args: unknown[]) => generatePlan(...args),
  createPlanItem: vi.fn(), updatePlanItem: vi.fn(), deletePlanItem: vi.fn(),
}));
vi.mock("@/services/api", () => ({
  apiFetcher: async (url: string) => (url.endsWith("/plan") ? [] : [{ id: "p1", name: "Chai", timezone: "Asia/Kolkata" }]),
}));
vi.mock("@/features/auth/hooks/use-me", () => ({ useMe: () => ({ can: () => allowed }) }));

const renderView = () =>
  render(
    <NuqsTestingAdapter>
      <SWRConfig value={{ provider: () => new Map() }}>
        <PlanView />
      </SWRConfig>
    </NuqsTestingAdapter>,
  );

describe("PlanView", () => {
  beforeEach(() => generatePlan.mockReset().mockResolvedValue({ ok: true, data: { ok: true } }));

  it("generates the next two weeks for the selected page", async () => {
    allowed = true;
    renderView();
    await userEvent.click(await screen.findByRole("button", { name: "Generate next 2 weeks" }));
    await waitFor(() => expect(generatePlan).toHaveBeenCalledWith("p1"));
  });

  it("hides the generate button without plans:manage", async () => {
    allowed = false;
    renderView();
    await screen.findByText("No plan items for this page.");
    expect(screen.queryByRole("button", { name: "Generate next 2 weeks" })).not.toBeInTheDocument();
  });
});
