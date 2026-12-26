import { expect, test } from "@playwright/test";
import { expectClean, watch } from "./support/guards";
import { OWNER } from "./support/accounts";
import { addPlanItem, queueCard, reelIdOf, waitForApproval } from "./support/reels";
import { signIn } from "./support/session";

const TITLE = "[Claude QA] E2E changes flow";
const COMMENT = "[Claude QA] Make the hook shorter";

test.describe.configure({ mode: "serial" });

let reelId = "";

test("requesting changes stores the comment and creates version 2, sent for approval again", async ({ page }) => {
  test.setTimeout(5 * 60_000);
  const seen = watch(page);
  await signIn(page, OWNER);
  await addPlanItem(page, TITLE, 180);
  await waitForApproval(page, TITLE);
  await expectClean(page, seen, "/approvals with a reel waiting");
  reelId = await reelIdOf(page, TITLE);

  await page.goto("/approvals");
  await queueCard(page, TITLE).getByRole("button", { name: "Request changes" }).click();
  await page.getByRole("dialog").getByLabel("What should change?").fill(COMMENT);
  await page.getByRole("dialog").getByRole("button", { name: "Send changes" }).click();

  // The worker regenerates; the queue shows version 2 and the thread keeps the owner's comment.
  await expect(async () => {
    await page.goto("/approvals");
    await expect(queueCard(page, TITLE).getByText("Version 2")).toBeVisible({ timeout: 8_000 });
    await expect(queueCard(page, TITLE).getByRole("button", { name: "Approve" })).toBeVisible({ timeout: 8_000 });
  }).toPass({ timeout: 2 * 60_000, intervals: [2_000] });

  await page.goto(`/reels/${reelId}`);
  await expect(page.getByText(COMMENT, { exact: true })).toBeVisible();
  await expect(page.getByText("applied in version 2")).toBeVisible();
  await expect(page.getByText("Version 1").first()).toBeVisible();
  await expectClean(page, seen, "reel detail with two versions");
});

test.describe("calendar", () => {
  // A tall viewport keeps the whole month grid on screen: the mouse drag needs the drop cell visible.
  test.use({ viewport: { width: 1280, height: 1800 } });

  test("dragging a reel to another day on the calendar reschedules it", async ({ page }) => {
  expect(reelId).not.toBe("");
  const seen = watch(page);
  await signIn(page, OWNER);
  await page.goto("/calendar?view=month");
  const handle = page.getByRole("button", { name: `Move ${TITLE} to another day` });
  await expect(handle).toBeVisible();
  await expectClean(page, seen, "/calendar (month)");
  const fromDay = (await handle.locator("xpath=ancestor::section[1]").getAttribute("aria-label")) ?? "";
  const target = new Date(`${fromDay}T00:00:00Z`);
  target.setUTCDate(target.getUTCDate() + 2);
  const toDay = target.toISOString().slice(0, 10);
  const cell = page.locator(`section[aria-label="${toDay}"]`);
  await expect(cell).toBeVisible();

  await page.waitForLoadState("networkidle", { timeout: 4_000 }).catch(() => undefined); // let the grid settle
  await handle.scrollIntoViewIfNeeded();
  const from = await handle.boundingBox();
  const to = await cell.boundingBox();
  expect(from && to).toBeTruthy();
  const viewport = page.viewportSize()!;
  expect(to!.y + to!.height / 2, "the drop cell is inside the viewport").toBeLessThan(viewport.height);
  await page.mouse.move(from!.x + from!.width / 2, from!.y + from!.height / 2);
  await page.mouse.down();
  await page.mouse.move(from!.x + from!.width / 2 + 10, from!.y + from!.height / 2 + 10, { steps: 4 });
  await page.mouse.move(to!.x + to!.width / 2, to!.y + to!.height / 2, { steps: 12 });
  await page.mouse.up();

  await expect(page.getByRole("alert").filter({ hasText: /\S/ })).toHaveCount(0);
  await expect(cell.getByText(TITLE)).toBeVisible();
  await page.reload();
  await expect(page.locator(`section[aria-label="${toDay}"]`).getByText(TITLE)).toBeVisible();
  await page.goto(`/reels/${reelId}`);
  await expect(page.getByText(toDay).first()).toBeVisible();
  await expectClean(page, seen, "reel after calendar reschedule");
});
});
