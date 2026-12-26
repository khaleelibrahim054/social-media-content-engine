import { expect, test } from "@playwright/test";
import { expectClean, watch } from "./support/guards";
import { OWNER } from "./support/accounts";
import { signIn } from "./support/session";

// The reels the earlier specs created (published, and waiting with two versions), seen on a phone.
test.use({ viewport: { width: 360, height: 740 } });

test("the flow's screens work at 360 px: queue, reel details, metrics, calendar, plan", async ({ page }) => {
  const seen = watch(page);
  await signIn(page, OWNER);

  await page.goto("/approvals");
  await page.getByRole("link", { name: "[Claude QA] E2E changes flow" }).click();
  await expect(page.getByText("Version 2").first()).toBeVisible();
  await expectClean(page, seen, "waiting reel detail (360 px)");

  await page.goto("/metrics");
  await page.getByRole("link", { name: "[Claude QA] E2E publish flow" }).first().click();
  await expect(page.getByText("Published", { exact: true }).first()).toBeVisible();
  await expectClean(page, seen, "published reel detail (360 px)");

  for (const route of ["/approvals", "/metrics", "/calendar", "/calendar?view=month", "/plan"]) {
    await page.goto(route);
    await expect(page.getByRole("heading").first()).toBeVisible();
    await expectClean(page, seen, `${route} after the flows (360 px)`);
  }
});
