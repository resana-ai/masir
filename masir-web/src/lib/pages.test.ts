import { NextRequest, NextResponse } from "next/server";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { translator } from "@/test/intl";
import { SESSION_COOKIE } from "./constants";

const jar = new Set<string>();
const GET = vi.fn();
vi.mock("next/headers", () => ({ cookies: async () => jar }));
vi.mock("next/navigation", () => ({
  notFound: () => {
    throw new Error("not found");
  },
}));
vi.mock("next-intl/server", () => ({
  setRequestLocale: vi.fn(),
  getTranslations: async ({ locale, namespace }: { locale: "fa" | "en"; namespace: string }) => translator(namespace, locale),
}));
vi.mock("next-intl/middleware", () => ({ default: () => () => NextResponse.next() }));
vi.mock("@/i18n/routing", () => ({ routing: {} }));
vi.mock("./api/client", () => ({ api: async () => ({ GET }) }));
vi.mock("react", async (original) => ({ ...(await original<typeof import("react")>()), cache: <T,>(read: T) => read }));

import proxy from "@/proxy";
import { flag, int, latin, list, pathId, text } from "./form";
import { formatter } from "./format";
import { keepInternal } from "./keep-internal";
import { isId, pageLocale, recordId, rightNow, titled } from "./page";
import { getMe } from "./session";

const id = "0c0e1a52-7f0a-4a59-9a55-0f5a9d3f1b11";
beforeEach(() => jar.clear());

describe("reading a form", () => {
  const form = new FormData();
  for (const [name, value] of [["name", "  سارا "], ["blank", " "], ["on", "on"], ["n", "۱۲٬۵۰۰"], ["ar", "٣"], ["word", "x"], ["days", "1"], ["days", ""], ["days", "2"], ["path", "a/b"]] as const) form.append(name, value);
  it("takes digits and separators as people type them", () => {
    expect([text(form, "name"), text(form, "blank"), text(form, "none")]).toEqual(["سارا", undefined, undefined]);
    expect([int(form, "n"), int(form, "ar"), int(form, "word"), int(form, "blank")]).toEqual([12500, 3, undefined, undefined]);
    expect([flag(form, "on"), flag(form, "none"), latin("۱ ۰۰۰")]).toEqual([true, false, "1000"]);
    expect(list(form, "days")).toEqual(["1", "2"]);
    expect(() => pathId(form, "path")).toThrow("Invalid path");
  });
});

describe("showing values", () => {
  it("follows the language", () => {
    const fa = formatter("fa");
    const en = formatter("en");
    expect([fa.number(1200), en.number(1200), fa.percent(0.25), en.percent(null)]).toEqual(["۱٬۲۰۰", "1,200", expect.stringContaining("۲۵"), "—"]);
    expect([fa.toman(500_000), fa.money({ amount: 5_000_000 }), fa.money(5_000_000)]).toEqual(Array(3).fill(expect.stringContaining("۵۰۰٬۰۰۰")));
    expect([fa.money(null), fa.date(null), fa.dateTime(undefined), fa.time("")]).toEqual(["—", "—", "—", "—"]);
    expect(fa.date("2026-12-23T08:00:00Z")).toContain("۱۴۰۵");
    expect(fa.dateTime("2026-12-23T08:00:00Z")).toContain("۱۱:۳۰");
    expect(fa.time("2026-12-23T08:00:00Z")).toBe("۱۱:۳۰");
    expect([fa.day("2026-12-26T12:00:00Z"), en.day("2026-12-26T12:00:00Z")]).toEqual([expect.stringMatching(/شنبه/), expect.stringMatching(/Saturday/)]);
    expect([fa.digits("Python 3"), fa.list(["الف", null, "ب", "الف"]), en.list(["a", "b"])]).toEqual(["Python ۳", "الف، ب", "a, b"]);
    expect(en.zone("Asia/Tehran")).toMatch(/Iran/);
  });
});

describe("a page", () => {
  it("knows its language, title and record", async () => {
    expect(await pageLocale(Promise.resolve({ locale: "en" }))).toBe("en");
    expect(await titled("week")({ params: Promise.resolve({ locale: "fa" }) })).toEqual({ title: translator("week")("title" as never) });
    expect(await recordId(Promise.resolve({ id }))).toBe(id);
    await expect(recordId(Promise.resolve({ id: "../etc" }))).rejects.toThrow("not found");
    expect([isId(id), isId(`${id}x`)]).toEqual([true, false]);
    expect(Math.abs(rightNow() - Date.now())).toBeLessThan(1000);
  });

  it("knows who is signed in", async () => {
    expect(await getMe()).toBeNull();
    expect(GET).not.toHaveBeenCalled();
    jar.add(SESSION_COOKIE);
    GET.mockResolvedValueOnce({ data: { name: "سارا" }, response: new Response() });
    expect(await getMe()).toEqual({ name: "سارا" });
    GET.mockResolvedValueOnce({ response: new Response(null, { status: 401 }) });
    expect(await getMe()).toBeNull();
    GET.mockResolvedValueOnce({ response: new Response(null, { status: 503 }) });
    await expect(getMe()).rejects.toThrow("503");
  });
});

describe("the gate in front of the pages", () => {
  const visit = (path: string, cookie = "") => proxy(new NextRequest(`http://localhost:3350${path}`, { headers: cookie ? { cookie } : {} }));
  it("sends a visitor of a personal page to the renewal, which sees the refresh cookie this page never gets", () => {
    const to = new URL(visit("/en/week?goal=1").headers.get("location")!);
    expect([to.pathname, to.searchParams.get("returnTo")]).toEqual(["/api/auth/refresh", "/en/week?goal=1"]);
  });
  it("lets everybody read the public pages and a signed-in person all of them", () => {
    for (const path of ["/", "/en", "/roles", "/resources/1", "/goalsmith"]) expect(visit(path).headers.get("location")).toBeNull();
    expect(visit("/week", `${SESSION_COOKIE}=x`).headers.get("location")).toBeNull();
  });
  it("keeps a rewrite inside this server and leaves foreign ones", () => {
    const request = new NextRequest("http://0.0.0.0:3350/roles");
    const rewrite = (to: string) => keepInternal(new NextResponse(null, { headers: { "x-middleware-rewrite": to } }), request).headers.get("x-middleware-rewrite");
    expect(rewrite("http://0.0.0.0:3350/fa/roles?a=1")).toBe(`${request.nextUrl.origin}/fa/roles?a=1`);
    expect(rewrite("https://other.test/x")).toBe("https://other.test/x");
  });
});
