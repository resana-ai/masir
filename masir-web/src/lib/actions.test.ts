import { beforeEach, describe, expect, it, vi } from "vitest";
import { translator } from "@/test/intl";

const refresh = vi.fn();
vi.mock("next/cache", () => ({ refresh }));
vi.mock("next/navigation", () => ({
  redirect: (to: string) => {
    throw new Error(`redirect ${to}`);
  },
}));
vi.mock("next-intl/server", () => ({ getTranslations: async (namespace: string) => translator(namespace) }));
vi.mock("./api/client", async () => {
  const problemCode = (problem?: { type: string }) => problem?.type.split("/").pop();
  return { isProblem: (value: unknown) => typeof value === "object" && value !== null && "type" in value, problemCode };
});

const answer = (status: number, error?: unknown) => ({ error, response: new Response(null, { status }) });

describe("settle", () => {
  beforeEach(() => refresh.mockClear());

  it("refreshes the page after success", async () => {
    const { settle } = await import("./actions");
    expect(await settle({ data: { id: 1 }, response: new Response("{}") }, "done")).toEqual({ ok: true, data: { id: 1 }, message: "done" });
    expect(refresh).toHaveBeenCalledOnce();
  });

  it("explains a known problem in the person's language", async () => {
    const { settle } = await import("./actions");
    const result = await settle(answer(403, { type: "https://masir.resana.ai/problems/goal-limit-reached", title: "x", status: 403 }));
    expect(result).toMatchObject({ ok: false, error: { status: 403, code: "goal-limit-reached" } });
    if (!result.ok) expect(result.error.title).toMatch(/هدف/);
    expect(refresh).not.toHaveBeenCalled();
  });

  it("points at the field the API refused", async () => {
    const { settle } = await import("./actions");
    const errors = [{ loc: ["body", "options", "max_weeks"], msg: "too large" }, { loc: ["body", "skills", 0], msg: "bad" }];
    const result = await settle(answer(422, { type: "https://masir.resana.ai/problems/validation-error", errors }));
    expect(result.ok ? null : Object.keys(result.error.fields ?? {})).toEqual(["max_weeks", "skills"]);
  });

  it("stays general about the unknown and signs in again when the session is gone", async () => {
    const { settle } = await import("./actions");
    const result = await settle(answer(500, "oops"));
    expect(result.ok ? null : result.error.detail).toBeTruthy();
    await expect(settle(answer(401))).rejects.toThrow("redirect /api/auth/refresh");
  });
});
