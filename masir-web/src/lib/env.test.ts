import { afterEach, beforeEach, expect, it, vi } from "vitest";

const GOOD = {
  ENVIRONMENT: "production",
  APP_URL: "https://masir.example.test",
  API_INTERNAL_URL: "http://masir-api:8000",
  OIDC_ISSUER: "http://core:8000",
  OIDC_PUBLIC_ISSUER: "https://core.example.test",
  SESSION_SECRET: "s".repeat(40),
};

beforeEach(() => {
  vi.resetModules();
  for (const [name, value] of Object.entries(GOOD)) vi.stubEnv(name, value);
});
afterEach(() => vi.unstubAllEnvs());

it("starts with real settings", async () => {
  const { env } = await import("./env");
  expect(env().APP_URL).toBe(GOOD.APP_URL);
});

it("does not start in production without a session secret, and does in development", async () => {
  vi.stubEnv("SESSION_SECRET", undefined);
  const { env } = await import("./env");
  expect(() => env()).toThrow("set: SESSION_SECRET");
  vi.stubEnv("ENVIRONMENT", "development");
  expect(env()).toBeTruthy();
});
