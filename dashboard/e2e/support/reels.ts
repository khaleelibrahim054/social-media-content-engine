import { expect, type Locator, type Page } from "@playwright/test";
import { localInputIn } from "./session";

/** Adds a plan item through the Plan screen (the QA page is the only page, so it is preselected). */
export async function addPlanItem(page: Page, title: string, minutesFromNow: number): Promise<void> {
  await page.goto("/plan");
  await page.getByRole("button", { name: "Add plan item" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Title").fill(title);
  await dialog.getByLabel("Goal").fill("Sell Christmas orders");
  await dialog.getByLabel("Hook").fill("Ever tasted a plum cake baked in a clay oven?");
  await dialog.getByLabel("Topic").fill("offers");
  await dialog.getByLabel("Length (seconds)").fill("30");
  await dialog.getByLabel(/^Planned time/).fill(localInputIn(minutesFromNow));
  await dialog.getByRole("button", { name: "Save" }).click();
  await expect(page.getByText(title)).toBeVisible();
}

export const queueCard = (page: Page, title: string): Locator =>
  page.locator("article", { has: page.getByRole("heading", { name: title }) });

/** Reloads the approval queue until the reel's generated version is waiting there. */
export async function waitForApproval(page: Page, title: string, timeoutMs = 180_000): Promise<Locator> {
  const card = queueCard(page, title);
  await expect(async () => {
    await page.goto("/approvals");
    await expect(card.getByRole("button", { name: "Approve" })).toBeVisible({ timeout: 8_000 });
  }).toPass({ timeout: timeoutMs, intervals: [2_000] });
  return card;
}

/** Opens the reel from its queue card and returns its id (from the URL). */
export async function reelIdOf(page: Page, title: string): Promise<string> {
  await queueCard(page, title).getByRole("link", { name: title }).click();
  await expect(page).toHaveURL(/\/reels\/[0-9a-f-]+/);
  return page.url().split("/reels/")[1];
}
