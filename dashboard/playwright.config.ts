import { defineConfig } from "@playwright/test";

const BASE_URL = "http://localhost:3100";

// The stack (API, worker, scheduler, dashboard on a fresh test database, all integrations Fake) is started by
// e2e/stack.sh. Specs share that database, so they run one after another in file order.
export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: 1,
  timeout: 120_000,
  expect: { timeout: 30_000 },
  reporter: "list",
  use: { baseURL: BASE_URL, trace: "on-first-retry" },
  webServer: {
    command: "bash e2e/stack.sh",
    url: `${BASE_URL}/sign-in`,
    timeout: 300_000,
    reuseExistingServer: process.env.E2E_REUSE_STACK === "1",
  },
  projects: [
    { name: "desktop", use: { viewport: { width: 1280, height: 800 } } },
  ],
});
