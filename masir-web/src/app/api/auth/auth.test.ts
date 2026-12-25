import { NextRequest } from "next/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const DISCOVERY = {
  authorization_endpoint: "http://oidc:8080/resana/authorize",
  token_endpoint: "http://oidc:8080/resana/token",
  end_session_endpoint: "http://oidc:8080/resana/endsession",
};

function cookieValue(response: Response, name: string): string | undefined {
  const header = response.headers.getSetCookie().find((c) => c.startsWith(`${name}=`));
  return header?.split(";")[0]?.slice(name.length + 1);
}

describe("Sign in with Resana (BFF)", () => {
  beforeEach(() => {
    vi.resetModules();
    vi.stubEnv("APP_URL", "http://localhost:3000");
    vi.stubEnv("OIDC_ISSUER", "http://oidc:8080/resana");
    vi.stubEnv("OIDC_PUBLIC_ISSUER", "http://localhost:8080/resana");
    vi.stubEnv("OIDC_CLIENT_ID", "masir-web");
    vi.stubEnv("OIDC_CLIENT_SECRET", "secret");
    vi.stubEnv("SESSION_SECRET", "test-session-secret-test-session-secret");
  });
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.unstubAllGlobals();
  });

  it.each([
    ["/en", "en"], ["/en/account?tab=profile", "en"], ["/account?lang=en", "fa"], ["/entries", "fa"],
  ])("asks Core to display the language of %s without sharing the destination", async (path, lang) => {
    vi.stubGlobal("fetch", vi.fn(async () => Response.json(DISCOVERY)));
    const { GET: login } = await import("./login/route");
    const request = new URL("http://localhost:3000/api/auth/login");
    request.searchParams.set("returnTo", path);
    const reply = await login(new NextRequest(request));
    const authorize = new URL(reply.headers.get("location") ?? "");
    expect(authorize.searchParams.get("ui_locales")).toBe(lang);
    for (const key of ["returnTo", "lang", "tab"]) expect(authorize.searchParams.has(key)).toBe(false);
    expect(authorize.searchParams.get("redirect_uri")).toBe("http://localhost:3000/api/auth/callback");
  });

  it("runs the PKCE flow end to end and sets an httpOnly session", async () => {
    const fetchMock = vi.fn(async (url: string | URL, init?: RequestInit) => {
      if (String(url).endsWith("/.well-known/openid-configuration")) return Response.json(DISCOVERY);
      if (String(url).endsWith("/v1/me")) {
        expect(new Headers(init?.headers).get("authorization")).toBe("Bearer access-123");
        return Response.json({ org_id: "org_first", orgs: [{ id: "org_first" }, { id: "org_demo" }] });
      }
      expect(String(url)).toBe(DISCOVERY.token_endpoint);
      const body = new URLSearchParams(String(init?.body));
      expect(body.get("grant_type")).toBe("authorization_code");
      expect(body.get("code_verifier")).toMatch(/^[\w-]{64}$/);
      expect(body.get("client_secret")).toBe("secret");
      return Response.json({ access_token: "access-123", expires_in: 900 });
    });
    vi.stubGlobal("fetch", fetchMock);
    const { GET: login } = await import("./login/route");
    const { GET: callback } = await import("./callback/route");

    const start = await login(new NextRequest("http://localhost:3000/api/auth/login?returnTo=/goals/x"));
    const authorize = new URL(start.headers.get("location") ?? "");
    expect(authorize.origin).toBe("http://localhost:8080");
    expect(authorize.searchParams.get("code_challenge_method")).toBe("S256");
    expect(authorize.searchParams.get("redirect_uri")).toBe("http://localhost:3000/api/auth/callback");
    const pending = cookieValue(start, "masir_oidc");
    expect(pending).toBeTruthy();

    const state = authorize.searchParams.get("state") ?? "";
    const done = await callback(
      new NextRequest(`http://localhost:3000/api/auth/callback?code=c1&state=${state}`, {
        headers: { cookie: `masir_oidc=${pending}; masir_org=org_demo` },
      }),
    );
    expect(done.headers.get("location")).toBe("http://localhost:3000/goals/x");
    expect(cookieValue(done, "masir_session")).toBe("access-123");
    expect(cookieValue(done, "masir_org")).toBe("org_demo");
    expect(done.headers.getSetCookie().find((c) => c.startsWith("masir_session="))).toMatch(/HttpOnly/i);
  });

  it("rejects a callback with a forged state", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => Response.json(DISCOVERY)),
    );
    const { GET: callback } = await import("./callback/route");
    const { seal } = await import("@/lib/oidc");
    const pending = await seal({ state: "real", verifier: "v", returnTo: "/goals" });
    const response = await callback(
      new NextRequest("http://localhost:3000/api/auth/callback?code=c1&state=forged", {
        headers: { cookie: `masir_oidc=${pending}` },
      }),
    );
    expect(response.headers.get("location")).toBe("http://localhost:3000/?auth=failed");
  });

  it("fails closed when the token exchange fails", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string | URL) =>
        String(url).includes("well-known") ? Response.json(DISCOVERY) : new Response("no", { status: 400 }),
      ),
    );
    const { GET: callback } = await import("./callback/route");
    const { seal } = await import("@/lib/oidc");
    const pending = await seal({ state: "s", verifier: "v", returnTo: "/goals" });
    const response = await callback(
      new NextRequest("http://localhost:3000/api/auth/callback?code=c1&state=s", {
        headers: { cookie: `masir_oidc=${pending}` },
      }),
    );
    expect(response.headers.get("location")).toBe("http://localhost:3000/?auth=failed");
  });

  it("signs out through the identity provider", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => Response.json(DISCOVERY)),
    );
    const { POST: logout } = await import("./logout/route");
    const response = await logout(new NextRequest("http://localhost:3000/api/auth/logout", { method: "POST" }));
    expect(response.status).toBe(303);
    expect(response.headers.get("location")).toContain("http://localhost:8080/resana/endsession");
    expect(cookieValue(response, "masir_session")).toBe("");
  });

  it("still signs out locally when discovery is down", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response("down", { status: 503 })),
    );
    const { POST: logout } = await import("./logout/route");
    const response = await logout(new NextRequest("http://localhost:3000/api/auth/logout", { method: "POST" }));
    expect(response.headers.get("location")).toBe("http://localhost:3000/");
  });

  it.each(["answers", "refuses", "stays silent"])("signing out ends the 30-day renewal: Core %s", async (core) => {
    vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
    const short = vi.spyOn(AbortSignal, "timeout").mockImplementation((ms) => {
      const stop = new AbortController();
      setTimeout(() => stop.abort(new DOMException("too late", "TimeoutError")), ms);
      return stop.signal;
    });
    const asked: [string, string][] = [];
    vi.stubGlobal(
      "fetch",
      vi.fn((url: string | URL, init?: RequestInit) => {
        asked.push([String(url), String(init?.body ?? "")]);
        if (core === "stays silent")
          return new Promise((_, stop) => init?.signal?.addEventListener("abort", () => stop(init.signal?.reason)));
        if (core === "refuses") return Promise.resolve(new Response("no", { status: 503 }));
        return Promise.resolve(String(url).includes("well-known") ? Response.json(DISCOVERY) : new Response(null));
      }),
    );
    try {
      const { POST: logout } = await import("./logout/route");
      const leaving = logout(
        new NextRequest("http://localhost:3000/api/auth/logout", {
          method: "POST",
          headers: { cookie: "masir_session=access-123; masir_refresh=renew-me" },
        }),
      );
      await vi.advanceTimersByTimeAsync(3_000); // no longer than this, whatever Core does
      const response = await leaving;
      const revoked = asked.find(([url]) => url === "http://oidc:8080/resana/oauth/revoke");
      expect(Object.fromEntries(new URLSearchParams(revoked?.[1]))).toMatchObject({ token: "renew-me", client_id: "masir-web", client_secret: "secret" });
      expect(response.status).toBe(303);
      expect(cookieValue(response, "masir_session")).toBe("");
      const gone = response.headers.getSetCookie().find((c) => c.startsWith("masir_refresh="));
      expect(gone).toMatch(/^masir_refresh=;/);
      expect(gone).toMatch(/Path=\/api\/auth(;|$)/);
      expect(gone).toMatch(/Max-Age=0|1970/);
    } finally {
      short.mockRestore();
      vi.useRealTimers();
    }
  });

  it("says so when Core does not answer, and asks Core again the next time", async () => {
    const fetchMock = vi.fn(async () => Response.json(DISCOVERY));
    fetchMock.mockRejectedValueOnce(new TypeError("fetch failed"));
    vi.stubGlobal("fetch", fetchMock);
    const { GET: login } = await import("./login/route");
    const down = await login(new NextRequest("http://localhost:3000/api/auth/login?returnTo=/en/account"));
    expect(down.headers.get("location")).toBe("http://localhost:3000/en?auth=failed");
    const up = await login(new NextRequest("http://localhost:3000/api/auth/login?returnTo=/account"));
    expect(up.headers.get("location")).toContain("http://localhost:8080/resana/authorize");
  });

  it.each([
    ["does not answer", undefined, false],
    ["is failing", 503, false],
    ["refuses the token", 400, true],
  ])("keeps the person signed in unless Core refuses the token: Core %s", async (_, status, forgotten) => {
    let sent = "";
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string | URL, init?: RequestInit) => {
        if (String(url).includes("well-known")) return Response.json(DISCOVERY);
        sent = String(init?.body);
        if (!status) throw new TypeError("fetch failed");
        return new Response("no", { status });
      }),
    );
    const { GET: refresh } = await import("./refresh/route");
    const response = await refresh(
      new NextRequest("http://localhost:3000/api/auth/refresh?returnTo=/account", {
        headers: { cookie: `masir_refresh=still-good` },
      }),
    );
    expect(response.headers.get("location")).toBe(
      forgotten ? "http://localhost:3000/api/auth/login?returnTo=%2Faccount" : "http://localhost:3000/?auth=failed",
    );
    expect(cookieValue(response, "masir_refresh")).toBe(forgotten ? "" : undefined);
    expect(new URLSearchParams(sent).get("client_secret")).toBe("secret");
  });
});

describe("the 15-minute session", () => {
  const visit = async (cookies: Record<string, string>) => {
    const { GET } = await import("./refresh/route");
    return GET(
      new NextRequest("http://localhost:3000/api/auth/refresh?returnTo=/account", {
        headers: { cookie: Object.entries(cookies).map(([name, value]) => `${name}=${value}`).join("; ") },
      }),
    );
  };
  const where = (response: Response) => new URL(response.headers.get("location")!).pathname;
  let renewals: string[];
  beforeEach(() => {
    vi.resetModules();
    vi.stubEnv("APP_URL", "http://localhost:3000");
    vi.stubEnv("OIDC_ISSUER", "http://oidc:8080/resana");
    vi.stubEnv("OIDC_CLIENT_ID", "masir-web");
    vi.stubEnv("SESSION_SECRET", "test-session-secret-test-session-secret");
    renewals = [];
    // like Core: every refresh token works once, the second use is refused
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string | URL, init?: RequestInit) => {
        if (String(url).includes("well-known")) return Response.json(DISCOVERY);
        const old = new URLSearchParams(String(init?.body)).get("refresh_token")!;
        if (renewals.includes(old)) return new Response("reuse", { status: 400 });
        renewals.push(old);
        return Response.json({ access_token: `access-${renewals.length}`, refresh_token: `${old}+`, expires_in: 900 });
      }),
    );
  });
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.unstubAllGlobals();
  });

  it("is renewed once for several tabs that ask at the same time", async () => {
    const tabs = await Promise.all([1, 2, 3, 4, 5].map(() => visit({ "masir_refresh": "r1" })));
    const late = await visit({ "masir_refresh": "r1", "masir_renewed": "1" }); // sent before the new cookie arrived
    for (const tab of [...tabs, late]) {
      expect([where(tab), cookieValue(tab, "masir_session")]).toEqual(["/account", "access-1"]);
    }
    expect(renewals).toEqual(["r1"]);
  });

  it("does not go in a circle when the product refuses the new session too", async () => {
    let cookies: Record<string, string> = { "masir_refresh": "r1" };
    const path: string[] = [];
    for (let n = 0; n < 5 && path.at(-1) !== "/"; n++) {
      const answer = await visit(cookies); // the page behind it answers 401 every time and sends the person back here
      path.push(where(answer));
      for (const name of ["masir_refresh", "masir_renewed"]) cookies = { ...cookies, [name]: cookieValue(answer, name) ?? cookies[name] ?? "" };
    }
    expect(path).toEqual(["/account", "/"]);
    expect(renewals).toEqual(["r1"]);
  });

  it("asks for a sign-in when there is nothing to renew", async () => {
    expect(where(await visit({}))).toBe("/api/auth/login");
  });
});

describe("where a person goes after signing in", () => {
  it.each(["/\t/evil.example", "/\n//evil.example", "//evil.example", "/\\evil.example", "https://evil.example", "//[", ""])(
    "never leaves this site for %j",
    async (value) => {
      const { safeReturnTo } = await import("@/lib/oidc");
      expect(new URL(safeReturnTo(value), "http://localhost:3000").origin).toBe("http://localhost:3000");
    },
  );

  it("keeps a page of this site with its search", async () => {
    const { safeReturnTo } = await import("@/lib/oidc");
    expect(safeReturnTo("/en/account?tab=data")).toBe("/en/account?tab=data");
  });
});

describe("small route handlers", () => {
  it("reports health", async () => {
    const { GET } = await import("../healthz/route");
    expect(await GET().json()).toEqual({ status: "ok" });
  });

  it("accepts valid web vitals and ignores junk", async () => {
    const log = vi.spyOn(console, "log").mockImplementation(() => {});
    const { POST } = await import("../vitals/route");
    const ok = await POST(
      new Request("http://x/api/vitals", {
        method: "POST",
        body: JSON.stringify({ name: "LCP", value: 1200, route: "/" }),
      }),
    );
    expect(ok.status).toBe(204);
    expect(log).toHaveBeenCalledOnce();
    await POST(new Request("http://x/api/vitals", { method: "POST", body: "nope" }));
    expect(log).toHaveBeenCalledOnce();
    log.mockRestore();
  });
});
