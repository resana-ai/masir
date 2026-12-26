import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { masirAIEnabled } from "@/lib/copilot";
import { WorkspaceRefineFor } from "./workspace-refine-for";

const { profile, chosen } = vi.hoisted(() => ({ profile: vi.fn(), chosen: vi.fn() }));
vi.mock("@/lib/session", () => ({ getMe: profile }));
vi.mock("next/headers", () => ({ cookies: async () => ({ get: chosen }) }));

const props = { target: "reflection_note", product: "masir", surface: "week.reflection", locale: "en" as const };

beforeEach(() => {
  vi.stubEnv("RESANA_COPILOT_URL", "https://core.example.com/copilot");
  vi.stubEnv("MASIR_AI_ENABLED", "true");
  profile.mockResolvedValue({ org_id: "org_1", orgs: [{ id: "org_1" }] });
  chosen.mockReturnValue({ value: "org_1" });
});
afterEach(() => {
  vi.resetAllMocks();
  vi.unstubAllEnvs();
});

it("keeps owned suggestions independent of workspace setup, but honors the explicit AI switch", async () => {
  vi.stubEnv("RESANA_COPILOT_URL", "");
  expect(masirAIEnabled()).toBe(true);
  expect(await WorkspaceRefineFor(props)).toBeNull();
  vi.stubEnv("RESANA_COPILOT_URL", "https://core.example.com/copilot");
  vi.stubEnv("MASIR_AI_ENABLED", "off");
  expect(masirAIEnabled()).toBe(false);
  expect(await WorkspaceRefineFor(props)).toBeNull();
  expect(profile).not.toHaveBeenCalled();
});

it("keeps refinement unavailable after a lost or unverified workspace", async () => {
  profile.mockResolvedValueOnce(null);
  expect(await WorkspaceRefineFor(props)).toBeNull();
  profile.mockResolvedValueOnce({ org_id: "org_1", orgs: [{ id: "org_2" }] });
  expect(await WorkspaceRefineFor(props)).toBeNull();
  profile.mockRejectedValueOnce(new Error("unavailable"));
  expect(await WorkspaceRefineFor(props)).toBeNull();
  chosen.mockReturnValueOnce({ value: "org_2" });
  expect(await WorkspaceRefineFor(props)).toBeNull();
});

it.each(["week.reflection", "milestone.description"])("enables %s in the verified workspace", async (surface) => {
  const control = await WorkspaceRefineFor({ ...props, surface });
  expect(control?.props).toMatchObject({ ...props, surface });
  expect(chosen).toHaveBeenCalledWith("masir_org");
});
