import { expect, type Page } from "@playwright/test";
import { now } from "../../src/lib/clock";

export async function signIn(page: Page, account: { email: string; password: string }): Promise<void> {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(account.email);
  await page.getByLabel("Password").fill(account.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/overview/);
}

/** On a phone-width screen the menu sits behind a button. */
export async function openMenu(page: Page): Promise<void> {
  await page.getByRole("heading").first().waitFor(); // the shell renders only once the session is known
  const toggle = page.getByRole("button", { name: "Menu", exact: true });
  if (await toggle.isVisible() && (await toggle.getAttribute("aria-expanded")) !== "true") await toggle.click();
}

export async function signOut(page: Page): Promise<void> {
  await openMenu(page);
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL(/\/sign-in/);
}

/** Local `YYYY-MM-DDTHH:mm` value for a `datetime-local` input, in Asia/Kolkata, `minutes` from now. */
export function localInputIn(minutes: number): string {
  const moment = new Date(now().getTime() + minutes * 60_000);
  const parts = new Intl.DateTimeFormat("sv-SE", {
    timeZone: "Asia/Kolkata", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23",
  }).format(moment);
  return parts.replace(" ", "T");
}
