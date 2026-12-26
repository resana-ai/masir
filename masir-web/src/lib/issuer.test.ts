import { afterEach, expect, it, vi } from "vitest";

afterEach(() => {
  vi.unstubAllEnvs();
  vi.resetModules();
});

it("discovers the local Core issuer on its Compose port", async () => {
  vi.stubEnv("ENVIRONMENT", "development");
  vi.stubEnv("OIDC_ISSUER", undefined);
  vi.stubEnv("OIDC_PUBLIC_ISSUER", undefined);
  expect((await import("./env")).env().OIDC_ISSUER).toBe("http://localhost:8080");
});

it("keeps the browser's issuer distinct from the private discovery URL", async () => {
  vi.stubEnv("ENVIRONMENT", "development");
  vi.stubEnv("OIDC_ISSUER", "http://core.internal:8181");
  vi.stubEnv("OIDC_PUBLIC_ISSUER", "https://core.example.test");
  expect((await import("./env")).env()).toMatchObject({
    OIDC_ISSUER: "http://core.internal:8181",
    OIDC_PUBLIC_ISSUER: "https://core.example.test",
  });
});
