// @vitest-environment node
import { once } from "node:events";
import { createServer } from "node:http";
import { afterEach, beforeAll, afterAll, it, expect, vi } from "vitest";
import { api } from "./client";

const state = vi.hoisted(() => ({ address: "", target: "", status: 401 }));
vi.mock("../env", () => ({ env: () => ({ API_INTERNAL_URL: state.address }) }));
vi.mock("next/headers", () => ({
  cookies: async () => new Map(),
  headers: async () => new Headers(state.target ? { "x-resana-return-to": state.target } : {}),
}));
vi.mock("next-intl/server", () => ({ getLocale: async () => "fa" }));
vi.mock("next/navigation", () => ({ redirect: (to: string) => { throw new Error(to); } }));

let requests = 0;
const server = createServer((_req, res) => {
  requests++;
  res.writeHead(state.status, { "content-type": "application/json" });
  res.end("{}");
});
beforeAll(async () => {
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  const address = server.address();
  if (!address || typeof address === "string") throw new Error("missing test port");
  state.address = "http://127.0.0.1:" + address.port;
});
afterEach(() => { vi.restoreAllMocks(); requests = 0; });
afterAll(() => { server.closeAllConnections(); server.close(); });

it("renews an expired deep link once without random middleware IDs during rendering", async () => {
  state.target = "/fa/skills?state=recent&view=table";
  state.status = 401;
  const client = await api();
  const random = vi.spyOn(Math, "random");
  await expect(client.GET("/api/v1/me/skills")).rejects.toThrow("/api/auth/refresh?returnTo=" + encodeURIComponent(state.target));
  expect(random).not.toHaveBeenCalled();
  expect(requests).toBe(1);
});
it.each([[401, ""], [403, "/en/skills"], [200, "/fa/skills"]] as const)(
  "preserves status %i on %s without renewal",
  async (status, target) => {
    state.target = target;
    state.status = status;
    const result = await (await api()).GET("/api/v1/me/skills");
    expect(result.response.status).toBe(status);
    expect(requests).toBe(1);
  },
);
