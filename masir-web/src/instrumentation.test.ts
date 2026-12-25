import { afterEach, expect, it, vi } from "vitest";
import { register } from "./instrumentation";

const registerOTel = vi.hoisted(() => vi.fn());
vi.mock("@vercel/otel", () => ({ registerOTel }));

afterEach(() => {
  vi.unstubAllEnvs();
  vi.restoreAllMocks();
});

it("the server does not start in production with development settings", () => {
  vi.stubEnv("ENVIRONMENT", "production");
  vi.stubEnv("SESSION_SECRET", undefined);
  expect(() => register()).toThrow("SESSION_SECRET");
  expect(registerOTel).not.toHaveBeenCalled();
  vi.stubEnv("NEXT_RUNTIME", "nodejs");
  const said = vi.spyOn(console, "error").mockImplementation(() => {});
  const exit = vi.spyOn(process, "exit").mockImplementation(() => {
    throw new Error("exit");
  });
  expect(() => register()).toThrow("exit");
  expect(exit).toHaveBeenCalledWith(1);
  expect(said).toHaveBeenCalledWith(expect.stringContaining("SESSION_SECRET"));
});

it("elsewhere it starts with tracing", () => {
  vi.stubEnv("ENVIRONMENT", "development");
  register();
  expect(registerOTel).toHaveBeenCalledWith({ serviceName: "masir-web" });
});
