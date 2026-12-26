import { beforeEach, describe, expect, it, vi } from "vitest";
import { ORG_COOKIE, SESSION_COOKIE } from "../constants";

const jar = new Map<string, string>();
vi.mock("next/headers", () => ({
  cookies: async () => ({ get: (name: string) => (jar.has(name) ? { value: jar.get(name) } : undefined), has: (name: string) => jar.has(name) }),
}));
vi.mock("next-intl/server", () => ({ getLocale: async () => "fa" }));
vi.mock("next/navigation", () => ({
  redirect: (to: string) => {
    throw new Error(`redirect ${to}`);
  },
  notFound: () => {
    throw new Error("not found");
  },
}));

import { GET as calendar } from "@/app/api/calendar/route";
import { GET as exportData } from "@/app/api/export/route";
import { statementsOf } from "../statements";
import { api, isProblem, problemCode } from "./client";
import { call } from "./raw";
import { ApiError, optional, unwrap } from "./server";

const fetched = vi.fn();
vi.stubGlobal("fetch", fetched);
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
/** The headers of the last request, whichever way it was made. */
const headers = () => {
  const [input, init] = fetched.mock.lastCall!;
  return input instanceof Request ? input.headers : new Headers(init.headers);
};

beforeEach(() => {
  fetched.mockReset();
  jar.clear();
  jar.set(SESSION_COOKIE, "token-1").set(ORG_COOKIE, "org_1");
});

describe("a call to the API", () => {
  it("carries the person, the language and the organisation, and drops empty filters", async () => {
    fetched.mockResolvedValue(json({ a: 1 }));
    expect((await call("GET", "/api/v1/x", { query: { q: "داده", page: 2, none: "", gone: null } })).data).toEqual({ a: 1 });
    const url = new URL(fetched.mock.lastCall![0]);
    expect([url.pathname, ...url.searchParams.keys()]).toEqual(["/api/v1/x", "q", "page"]);
    expect([headers().get("Authorization"), headers().get("X-Resana-Org"), headers().get("Accept-Language")]).toEqual(["Bearer token-1", "org_1", "fa"]);
  });

  it("leaves the organisation out of personal calls and everything out of public ones", async () => {
    fetched.mockImplementation(async () => json({}));
    await call("POST", "/x", { personal: true, body: { a: 1 } });
    expect([headers().get("X-Resana-Org"), headers().get("Content-Type")]).toEqual([null, "application/json"]);
    await call("GET", "/x", { anonymous: true });
    expect([headers().get("Authorization"), headers().get("X-Resana-Org")]).toEqual([null, null]);
    await call("GET", "/x", { org: "org_2" });
    expect(headers().get("X-Resana-Org")).toBe("org_2");
  });

  it("survives an empty answer and one that is not JSON", async () => {
    fetched.mockResolvedValueOnce(new Response(null, { status: 204 }));
    expect((await call("DELETE", "/x")).data).toEqual({});
    fetched.mockResolvedValueOnce(new Response("<html>", { status: 502 }));
    const broken = await call("GET", "/x");
    expect([broken.data, broken.error, broken.response.status]).toEqual([undefined, undefined, 502]);
  });

  it("says that Masir is unavailable when nothing answers in time, instead of breaking the page", async () => {
    fetched.mockRejectedValueOnce(new DOMException("late", "TimeoutError"));
    const late = await call("POST", "/x", { timeout: 5 });
    expect([late.data, problemCode(late.error as never), late.response.status]).toEqual([undefined, "unavailable", 504]);
  });

  it("is made the same way by the typed client", async () => {
    // an answer can be read once, so every request gets its own
    fetched.mockImplementation(async () => json({ skill_id: "s", statements: [{ level: 1, statement_fa: "یک", statement_en: "one" }, { level: 0, statement_fa: "صفر", statement_en: "zero" }] }));
    expect(await statementsOf(["s", "s"], "fa")).toEqual(new Map([["s", ["صفر", "یک"]]]));
    expect(fetched).toHaveBeenCalledOnce();
    expect(headers().get("Authorization")).toBe("Bearer token-1");
    jar.clear();
    await (await api()).GET("/api/v1/skills", { params: { query: { q: "sql" } } });
    expect([headers().get("Authorization"), headers().get("X-Resana-Org")]).toEqual([null, null]);
  });
});

describe("the answer", () => {
  const answer = (status: number, data?: unknown, error?: unknown) => ({ data, error, response: new Response(null, { status }) });

  it("signs in again, says not found, or carries the problem", () => {
    expect(unwrap(answer(200, { a: 1 }))).toEqual({ a: 1 });
    expect(() => unwrap(answer(401))).toThrow("redirect /api/auth/refresh");
    expect(() => unwrap(answer(404))).toThrow("not found");
    const problem = { type: "https://masir.resana.ai/problems/org-admin-required", title: "No", status: 403 };
    try {
      unwrap(answer(403, undefined, problem));
      expect.unreachable();
    } catch (error) {
      expect(error).toBeInstanceOf(ApiError);
      expect(error).toMatchObject({ status: 403, problem, message: "No" });
    }
    expect(() => unwrap(answer(500, undefined, "oops"))).toThrow("API request failed (500)");
    expect([isProblem(null), isProblem(problem), problemCode(problem)]).toEqual([false, true, "org-admin-required"]);
  });

  it("hides what the person may not see", () => {
    expect([optional(answer(403)), optional(answer(404)), optional(answer(200, 1))]).toEqual([null, null, 1]);
  });
});

describe("files", () => {
  it("gives the calendar only to a signed-in person", async () => {
    fetched.mockResolvedValue(new Response("BEGIN:VCALENDAR"));
    const file = await calendar();
    expect([file.headers.get("Content-Type"), await file.text()]).toEqual(["text/calendar; charset=utf-8", "BEGIN:VCALENDAR"]);
    fetched.mockResolvedValue(new Response(null, { status: 503 }));
    expect((await calendar()).status).toBe(503);
    jar.clear();
    expect((await calendar()).status).toBe(401);
  });

  it("exports the person's data as a file, without an organisation", async () => {
    fetched.mockResolvedValue(json({ goals: [] }));
    const file = await exportData();
    expect(file.headers.get("Content-Disposition")).toContain("masir-data.json");
    expect(await file.json()).toEqual({ goals: [] });
    expect(headers().get("X-Resana-Org")).toBeNull();
    fetched.mockResolvedValue(json({}, 500));
    expect((await exportData()).status).toBe(500);
  });
});
