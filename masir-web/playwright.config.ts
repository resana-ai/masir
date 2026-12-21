import { defineConfig, devices } from "@playwright/test";

/**
 * Runs against a running stack: Resana Core, masir-api and this app. People sign up on
 * Core itself, so CORE_URL and MAILPIT_URL are needed. CHROME_PATH pins a browser in a sandbox.
 */
const launchOptions = process.env.CHROME_PATH
  ? { executablePath: process.env.CHROME_PATH, args: ["--no-sandbox", "--no-proxy-server"] }
  : {};

export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  timeout: 90_000,
  // a shared, slow machine may set more; five seconds is what people should get
  expect: { timeout: Number(process.env.EXPECT_TIMEOUT ?? 5_000) },
  reporter: [["list"]],
  use: {
    actionTimeout: Number(process.env.ACTION_TIMEOUT ?? 15_000),
    baseURL: process.env.BASE_URL ?? "http://localhost:3350",
    locale: "fa-IR",
    timezoneId: "Asia/Tehran",
    trace: "retain-on-failure",
    launchOptions,
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } } }],
});
