import { expect, test } from "@playwright/test";
import { expectClean, watch } from "./support/guards";
import { OWNER } from "./support/accounts";
import { addPlanItem, queueCard, reelIdOf, waitForApproval } from "./support/reels";
import { signIn } from "./support/session";

const TITLE = "[Claude QA] E2E publish flow";

test("plan → generate → approve in the dashboard → publish (Fake Instagram) → metrics visible", async ({ page }) => {
  test.setTimeout(8 * 60_000);
  const seen = watch(page);
  await signIn(page, OWNER);

  // Plan: the owner adds an item a few minutes ahead; the page's agent plan can also be asked for.
  await addPlanItem(page, TITLE, 3);
  await page.getByRole("button", { name: "Generate next 2 weeks" }).click();
  await expect(page.getByRole("alert").filter({ hasText: /\S/ })).toHaveCount(0);

  // Generate: the scheduler turns the item into a reel and the worker renders it (Fake pipeline).
  const card = await waitForApproval(page, TITLE);
  await expectClean(page, seen, "/approvals with a reel waiting");
  await expect(card.getByText("Version 1")).toBeVisible();
  const reelId = await reelIdOf(page, TITLE);

  // Approve: from the queue.
  await page.goto("/approvals");
  await queueCard(page, TITLE).getByRole("button", { name: "Approve" }).click();
  await expect(queueCard(page, TITLE)).toHaveCount(0);

  // Publish: at its slot the scheduler enqueues the publish job and the Fake Instagram takes it.
  await expect(async () => {
    await page.goto(`/reels/${reelId}`);
    await expect(page.getByText("Published", { exact: true }).first()).toBeVisible({ timeout: 8_000 });
  }).toPass({ timeout: 5 * 60_000, intervals: [3_000] });

  // Metrics: collected from the Fake Instagram after publishing.
  await expect(async () => {
    await page.goto("/metrics");
    await expect(page.getByRole("link", { name: TITLE })).toBeVisible({ timeout: 20_000 }); // the API can be slow
  }).toPass({ timeout: 3 * 60_000, intervals: [3_000] });
  // The Fake Instagram reports 1000+ views for every reel; the row shows real figures, not zeros.
  const row = page.getByRole("row").filter({ has: page.getByRole("link", { name: TITLE }) });
  await expect(row.getByRole("cell").nth(2)).toHaveText(/^[1-9][\d,.\s]*$/);
  await expect(row.getByRole("cell").nth(4)).toHaveText(/\d/);
  await expectClean(page, seen, "/metrics after publishing");
});
