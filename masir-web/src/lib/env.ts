import "server-only";
import { z } from "zod";
import { unfit } from "./production";

/** Server-side configuration, validated once. Values come from the Helm ConfigMap / ExternalSecret. */

const schema = z.object({
  /** Where this server reaches masir-api inside the cluster or the compose network. */
  API_INTERNAL_URL: z.url().default("http://localhost:9350"),
  /** This app's public address (the OIDC redirect and cookie security follow it). */
  APP_URL: z.url().default("http://localhost:3350"),
  /** Resana Core's issuer: sign-in discovery and token verification. */
  OIDC_ISSUER: z.url().default("http://localhost:8080"),
  /** Issuer as the browser sees it, when it differs from the in-cluster address (local compose). */
  OIDC_PUBLIC_ISSUER: z.url().optional(),
  /** The public PKCE client this app is registered as in Core. */
  OIDC_CLIENT_ID: z.string().default("masir-web"),
  /** Only for a confidential client; the registered clients are public. */
  OIDC_CLIENT_SECRET: z.string().optional(),
  /** Naming Core scopes disables its defaults. Skill suggestions read the learner's own profile.
   * Explicit OIDC_SCOPES replaces this request. Core still restricts masir.ops:* to staff. */
  OIDC_SCOPES: z.string().default(
    "openid profile email offline_access masir.roles:read masir.goals:read masir.goals:write masir.resources:write masir.settings:write masir.org:read masir.ops:read masir.ops:write core.me:read core.ai:use core.agents:write core.approvals:write",
  ),
  /** Signs the short-lived cookies of a login in flight; at least 32 characters, from Vault. */
  SESSION_SECRET: z.string().min(32).default("dev-only-session-secret-change-me-000000"),
});

export type Env = z.infer<typeof schema>;

let cached: Env | undefined;

export function env(): Env {
  if (cached) return cached;
  const wrong = unfit(process.env);
  if (wrong.length) throw new Error(`Not fit for production, set: ${wrong.join(", ")}`);
  cached = schema.parse(process.env);
  return cached;
}
