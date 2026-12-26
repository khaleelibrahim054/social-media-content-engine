import { expect, test } from "@playwright/test";
import { expectClean, watch } from "./support/guards";
import { OWNER, QA_PAGE_NAME } from "./support/accounts";
import { signIn } from "./support/session";

// The seeded QA page has no connections. Publishing and Telegram messages need them, so the owner connects the
// page (Fake Instagram and Fake Telegram) through the page editor, the way they would on a real page.
test("the owner connects the page to Instagram and Telegram in the page editor", async ({ page }) => {
  const seen = watch(page);
  await signIn(page, OWNER);
  await page.goto("/pages");
  await page.getByRole("link", { name: QA_PAGE_NAME }).click();

  await expect(page.getByRole("heading", { name: `Edit ${QA_PAGE_NAME}` })).toBeVisible();
  for (let step = 0; step < 5; step++) await page.getByRole("button", { name: "Next", exact: true }).click();
  await page.getByLabel("Instagram user id").fill("17841400000000000");
  await page.getByLabel("Instagram access token").fill("e2e-fake-instagram-token");
  await page.getByLabel("Telegram chat id").fill("4242");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page).toHaveURL(/\/pages$/);

  await page.getByRole("link", { name: QA_PAGE_NAME }).click();
  for (let step = 0; step < 5; step++) await page.getByRole("button", { name: "Next", exact: true }).click();
  await expect(page.getByText("A token is stored. Leave empty to keep it.")).toBeVisible();
  await page.getByRole("button", { name: "Test Instagram" }).click();
  await expect(page.getByText("Test passed.").first()).toBeVisible();
  await page.getByRole("button", { name: "Test Telegram" }).click();
  await expect(page.getByText("Test passed.").nth(1)).toBeVisible();
  await expectClean(page, seen, "page editor, connections step");
});
