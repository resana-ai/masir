import { readdirSync } from "node:fs";
import { NextRequest } from "next/server";
import { expect, it } from "vitest";
import proxy from "./proxy";
import { SESSION_COOKIE } from "./lib/constants";

const from = "x-resana-return-to";
const path = "/en/roadmaps/review?stage=offer";
const origin = "http://localhost:3000";
it("overwrites a client hint with the actual private page when a cookie exists but the API rejects it", () => {
  const req = new NextRequest(origin + path + "&_rsc=flight", {
    headers: {cookie: SESSION_COOKIE+"=expired", [from]: "/account", "accept-language":"en"}
  });
  const response = proxy(req);
  expect(response.headers.get("x-middleware-request-" + from)).toBe(path);
  expect(response.headers.get(from)).toBeNull();
});
it("never lets a public page supply a private return address", () => {
  const req = new NextRequest(origin + "/en", {headers:{[from]:"/account", "accept-language":"en"}});
  expect(proxy(req).headers.get("x-middleware-request-" + from)).toBeNull();
});
it("returns by GET instead of replaying an expired form submission", () => {
  const response = proxy(new NextRequest(origin+path, {method:"POST"}));
  expect(response.status).toBe(303);
  const to = new URL(response.headers.get("location")!);
  expect(to.pathname).toBe("/api/auth/refresh");
  expect(to.searchParams.get("returnTo")).toBe(path);
});

it("covers every top-level signed-in page including new tools", () => {
  const pages=readdirSync("src/app/[locale]/(app)", { withFileTypes: true })
    .filter(entry=>entry.isDirectory() && !entry.name.startsWith("_"))
    .map(entry=>entry.name);
  expect(pages.length).toBeGreaterThan(5);
  for (const page of pages) {
    for (const prefix of ["/en", "/fa", ""]) {
      const address=prefix+"/"+page+"?source=assistant";
      const response=proxy(new NextRequest(origin+address));
      expect(response.status, address).toBe(307);
      const next=new URL(response.headers.get("location")!);
      expect(next.pathname,address).toBe("/api/auth/refresh");
      expect(next.searchParams.get("returnTo"),address).toBe(address);
    }
  }
});
