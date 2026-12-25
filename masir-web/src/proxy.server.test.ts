// @vitest-environment node
import "next/dist/server/node-environment-baseline";
import { adapter } from "next/dist/server/web/adapter";
import { getRelativeURL } from "next/dist/shared/lib/router/utils/relativize-url";
import { NextRequest, NextResponse } from "next/server";
import { afterEach, describe, expect, it, vi } from "vitest";
import config from "../next.config";
import { SESSION_COOKIE } from "./lib/constants";
import { keepInternal } from "./lib/keep-internal";
import proxy from "./proxy";

afterEach(() => {
  vi.unstubAllEnvs();
});

// The standalone router resolves proxy responses against the original listener URL.
async function route(origin: string, path: string, signedIn = false) {
  const url = origin + path;
  const { response, waitUntil } = await adapter({
    handler: async (request) => proxy(request),
    page: "/proxy",
    skipProxyUrlNormalize: config.skipProxyUrlNormalize ?? false,
    request: {
      url,
      method: "GET",
      headers: {
        host: "app.example.test",
        "accept-language": "en",
        ...(signedIn && { cookie: `${SESSION_COOKIE}=sample` }),
        ...(path.includes("_rsc=") && { rsc: "1" }),
      },
      signal: new AbortController().signal,
    },
  });
  await waitUntil;
  const target = response.headers.get("x-middleware-rewrite") ?? response.headers.get("location");
  return target ? getRelativeURL(target, url) : null;
}

describe("standalone locale routing", () => {
  it.each(["127.0.0.1", "[::1]", "0.0.0.0", "localhost"])("stays on the listener at %s", async (host) => {
    const origin = `http://${host}:3000`;
    expect(await route(origin, "/")).toBe("/fa");
    expect(await route(origin, "/account?tab=me", true)).toBe("/fa/account?tab=me");
    expect(await route(origin, "/account?tab=me&_rsc=abc", true)).toBe("/fa/account?tab=me&_rsc=abc");
    expect(await route(origin, "/fa/account?tab=me", true)).toBe("/account?tab=me");
    expect(await route(origin, "/en/account", true)).toBeNull();
    expect(await route(origin, "/en/account?tab=me")).toBe("/api/auth/refresh?returnTo=%2Fen%2Faccount%3Ftab%3Dme");
  });

  it("restores the listener without interpreting a double-slash path as a host", () => {
    vi.stubEnv("__NEXT_NO_MIDDLEWARE_URL_NORMALIZE", "true");
    const request = new NextRequest("http://127.0.0.1:3000/account");
    const response = NextResponse.rewrite("http://localhost:3000//other.example.test/path?tab=me");
    expect(keepInternal(response, request).headers.get("x-middleware-rewrite")).toBe(
      "http://127.0.0.1:3000//other.example.test/path?tab=me",
    );
  });

  it("keeps existing proxy-origin routing when the host is not a loopback alias", () => {
    const request = new NextRequest("http://0.0.0.0:3000/account");
    const url = "http://app.localhost:3000/account";
    Object.defineProperty(request, "url", { value: url });
    const response = NextResponse.rewrite(new URL("/fa/account?tab=me", url));
    expect(keepInternal(response, request).headers.get("x-middleware-rewrite")).toBe(
      "http://0.0.0.0:3000/fa/account?tab=me",
    );
  });

  it("leaves unrelated rewrites alone", () => {
    const request = new NextRequest("http://127.0.0.1:3000/account");
    const target = "https://other.example.test/fa/account";
    const response = NextResponse.rewrite(target);
    expect(keepInternal(response, request).headers.get("x-middleware-rewrite")).toBe(target);
  });
});
