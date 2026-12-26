import { afterEach, expect, it, vi } from "vitest";

afterEach(() => {
  vi.unstubAllEnvs();
  vi.resetModules();
});

it("requests the registered read access for the learner's own profile alongside assistant access", async () => {
  vi.stubEnv("OIDC_SCOPES", undefined);
  const { env } = await import("./env");
  const core = env().OIDC_SCOPES.split(/\s+/).filter((s) => s.startsWith("core."));
  expect(core.sort()).toEqual(["core.agents:write", "core.ai:use", "core.approvals:write", "core.me:read"]);
});

it("preserves an explicit request that excludes profile access", async () => {
  const scopes = "openid profile masir.roles:read masir.goals:read core.ai:use";
  vi.stubEnv("OIDC_SCOPES", scopes);
  const { env } = await import("./env");
  expect(env().OIDC_SCOPES).toBe(scopes);
});
