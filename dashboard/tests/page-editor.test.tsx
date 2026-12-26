import "@testing-library/jest-dom/vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { SWRConfig } from "swr";
import { PageEditorForm } from "@/features/pages/components/page-editor-form";

const createPage = vi.fn();
vi.mock("@/services/pages-service", () => ({
  createPage: (...args: unknown[]) => createPage(...args),
  updatePage: vi.fn(),
}));
vi.mock("@/services/api", () => ({
  apiFetcher: async () => ({ ttsVoices: ["Aadhi"], ttsEmotions: ["neutral", "happy"] }),
}));
vi.mock("@/features/auth/hooks/use-me", () => ({ useMe: () => ({ can: () => true }) }));

const setup = (onSaved = vi.fn()) => {
  render(
    <SWRConfig value={{ provider: () => new Map() }}>
      <PageEditorForm onSaved={onSaved} />
    </SWRConfig>,
  );
  return userEvent.setup();
};
const next = (user: ReturnType<typeof userEvent.setup>) => user.click(screen.getByRole("button", { name: "Next" }));

describe("PageEditorForm", () => {
  beforeEach(() => createPage.mockReset());

  it("blocks the first step on an empty name and an invalid slug", async () => {
    const user = setup();
    await next(user);
    expect(await screen.findByText("Enter a name.")).toBeInTheDocument();
    expect(screen.getByText("Enter a slug.")).toBeInTheDocument();
    await user.type(screen.getByLabelText("Name"), "Chai");
    await user.type(screen.getByLabelText("Slug"), "Not A Slug");
    await next(user);
    expect(await screen.findByText("Use lowercase letters, digits and single hyphens.")).toBeInTheDocument();
    expect(screen.queryByLabelText("About the page")).not.toBeInTheDocument();
  });

  it("rejects min above max, a bad colour, then submits the right payload", async () => {
    createPage.mockResolvedValue({ ok: true, data: { id: "p1" } });
    const onSaved = vi.fn();
    const user = setup(onSaved);
    await user.type(screen.getByLabelText("Name"), "Chai Page");
    await user.type(screen.getByLabelText("Slug"), "chai-page");
    await next(user);

    const min = await screen.findByLabelText("Shortest reel (seconds)");
    await user.clear(min);
    await user.type(min, "50");
    await next(user);
    expect(await screen.findByText("The minimum length cannot be above the maximum.")).toBeInTheDocument();
    await user.clear(min);
    await user.type(min, "20");
    await user.type(screen.getByLabelText("Base hashtags"), "#chai #kerala");
    await next(user);

    const primary = await screen.findByLabelText(/Primary colour/);
    await user.clear(primary);
    await user.type(primary, "blue");
    await next(user);
    expect(await screen.findByText("Enter a colour as #RRGGBB.", { selector: "p" })).toBeInTheDocument();
    await user.clear(primary);
    await user.type(primary, "#112233");
    await waitFor(() => expect(screen.getByLabelText("Voice")).toHaveValue("Aadhi"));
    await next(user);

    await user.click(await screen.findByRole("button", { name: "Create page" }));
    await waitFor(() => expect(createPage).toHaveBeenCalledTimes(1));
    const body = createPage.mock.calls[0][0];
    expect(body).toMatchObject({
      name: "Chai Page", slug: "chai-page", timezone: "Asia/Kolkata", active: true,
      igUserId: null, igAccessToken: null, telegramChatId: null,
    });
    expect(body.profile).toMatchObject({
      brand: { primary: "#112233", font: "Manjari" },
      voice: { name: "Aadhi", defaultEmotion: "neutral" },
      reelLengthSec: { min: 20, max: 45 },
      hashtagsBase: ["#chai", "#kerala"],
      assets: [],
    });
    await waitFor(() => expect(onSaved).toHaveBeenCalled());
  });
});
