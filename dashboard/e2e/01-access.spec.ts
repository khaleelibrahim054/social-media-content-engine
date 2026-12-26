import { expect, test } from "@playwright/test";
import { expectClean, watch } from "./support/guards";
import { OWNER, REVIEWER } from "./support/accounts";
import { openMenu, signIn, signOut } from "./support/session";

const OWNER_SCREENS = ["/overview", "/calendar", "/approvals", "/pages", "/pages/new", "/plan", "/metrics", "/jobs", "/users", "/roles", "/audit", "/settings", "/profile"];
const SIZES = [
  { name: "desktop", viewport: { width: 1280, height: 800 } },
  { name: "360 px", viewport: { width: 360, height: 740 } },
];

for (const size of SIZES) {
  test.describe(`Owner, every screen, ${size.name}`, () => {
    test.use({ viewport: size.viewport });

    test("opens without console errors, raw keys or horizontal overflow", async ({ page }) => {
      test.setTimeout(3 * 60_000);
      const seen = watch(page);
      await signIn(page, OWNER);
      for (const route of OWNER_SCREENS) {
        await page.goto(route);
        await expect(page.getByRole("heading").first()).toBeVisible();
        await expect(page.getByText("You do not have permission")).toHaveCount(0);
        await expectClean(page, seen, `${route} (${size.name})`);
      }
    });
  });

  test.describe(`Reviewer, ${size.name}`, () => {
    test.use({ viewport: size.viewport });

    test("cannot see users or settings, in the menu or by deep link", async ({ page }) => {
      const seen = watch(page);
      await signIn(page, REVIEWER);
      await openMenu(page);
      const nav = page.getByRole("navigation", { name: "Main navigation" });
      await expect(nav.getByRole("link", { name: "Approval queue" })).toBeVisible();
      for (const hidden of ["Users", "Settings", "Roles & permissions", "Jobs"]) {
        await expect(nav.getByRole("link", { name: hidden, exact: true })).toHaveCount(0);
      }
      for (const route of ["/users", "/settings", "/roles", "/jobs"]) {
        await page.goto(route);
        await expect(page.getByText("You do not have permission to open this screen.")).toBeVisible();
      }
      for (const route of ["/overview", "/calendar", "/approvals", "/profile"]) {
        await page.goto(route);
        await expect(page.getByText("You do not have permission")).toHaveCount(0);
        await expectClean(page, seen, `${route} as Reviewer (${size.name})`);
      }
      await signOut(page);
    });
  });
}

test("a wrong password shows one message and no session", async ({ page }) => {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(OWNER.email);
  await page.getByLabel("Password").fill("not-the-password");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("alert")).toBeVisible();
  await page.goto("/overview");
  await expect(page).toHaveURL(/\/sign-in/);
});
