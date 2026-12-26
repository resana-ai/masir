import { expect, it } from "vitest";
import { unfit } from "./production";

const good = {
  ENVIRONMENT: "production",
  APP_URL: "https://masir.example.test",
  OIDC_ISSUER: "http://core:8000",
  OIDC_PUBLIC_ISSUER: "https://core.example.test",
  API_INTERNAL_URL: "http://masir-api:8000",
  SESSION_SECRET: "x".repeat(40),
};

it("names each setting that is not fit for production", () => {
  expect(unfit(good)).toEqual([]);
  expect(unfit({ ...good, APP_URL: "http://localhost:3350" })).toEqual(["APP_URL"]);
  expect(unfit({ ...good, OIDC_PUBLIC_ISSUER: undefined })).toEqual(["OIDC_ISSUER"]);
  expect(unfit({ ...good, SESSION_SECRET: "dev-only-session-secret-change-me-000000" })).toEqual(["SESSION_SECRET"]);
  expect(unfit({ ENVIRONMENT: "production" })).toEqual(["APP_URL", "OIDC_ISSUER", "API_INTERNAL_URL", "SESSION_SECRET"]);
  expect(unfit({})).toEqual([]);
});
