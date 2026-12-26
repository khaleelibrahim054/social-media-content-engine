import { readFileSync } from "node:fs";
import { join } from "node:path";
import { expect, type Page } from "@playwright/test";

const KEYS = Object.keys(JSON.parse(readFileSync(join(process.cwd(), "messages/en.json"), "utf8")) as Record<string, string>);
const KEY_SET = new Set(KEYS);

// The Fake storage integration signs links on this host; it does not exist, so the browser gets an empty answer.
const FAKE_MEDIA_HOST = "fake-storage.test";

export interface Watch {
  errors: string[];
}

/** Collects console errors and uncaught page errors from now on. */
export function watch(page: Page): Watch {
  const seen: Watch = { errors: [] };
  void page.route(`https://${FAKE_MEDIA_HOST}/**`, (route) => route.fulfill({ status: 200, body: "" }));
  page.on("console", (message) => {
    // "Failed to load resource" is reported precisely, with its URL, by the requestfailed / response handlers.
    if (message.type() === "error" && !message.text().startsWith("Failed to load resource")) seen.errors.push(`console: ${message.text()}`);
  });
  page.on("response", (response) => {
    if (response.status() >= 400) seen.errors.push(`http ${response.status()}: ${response.url()}`);
  });
  page.on("requestfailed", (request) => {
    const reason = request.failure()?.errorText ?? "";
    if (reason !== "net::ERR_ABORTED") seen.errors.push(`request failed: ${request.url()} (${reason})`); // aborted = navigated away
  });
  page.on("request", (request) => {
    const { protocol, hostname } = new URL(request.url());
    const local = hostname === "localhost" || hostname === FAKE_MEDIA_HOST || protocol === "data:" || protocol === "blob:";
    if (!local) seen.errors.push(`loaded from the internet: ${request.url()}`);
  });
  page.on("pageerror", (error) => seen.errors.push(`pageerror: ${error.message}`));
  return seen;
}

/** Fails on a console error, a locale key shown as text, or a page wider than the viewport. */
export async function expectClean(page: Page, seen: Watch, where: string): Promise<void> {
  await page.waitForLoadState("networkidle", { timeout: 4_000 }).catch(() => undefined); // a page may keep polling
  const lines = await page.evaluate(() => document.body.innerText.split("\n").map((line) => line.trim()));
  const raw = lines.filter((line) => KEY_SET.has(line));
  expect(raw, `raw locale keys on ${where}`).toEqual([]);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow, `horizontal overflow on ${where}`).toBeLessThanOrEqual(0);
  expect(seen.errors, `console errors on ${where}`).toEqual([]);
}
