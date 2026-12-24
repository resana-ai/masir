import { type BrandId, PRODUCTS } from "@resana/ui/brand";

/** httpOnly cookie with the access token from "Sign in with Resana" (never readable by JS). */
export const SESSION_COOKIE = "masir_session";
/** The active organisation, sent to the API as X-Resana-Org. */
export const ORG_COOKIE = "masir_org";
/** Short-lived state of an OIDC login in flight (state, PKCE verifier, return path), signed. */
export const OIDC_COOKIE = "masir_oidc";

/** Refresh token of the sign-in (httpOnly, only sent to /api/auth): when the 15-minute access token is gone the panel renews it quietly. */
export const REFRESH_COOKIE = "masir_refresh";
/** For ten seconds after a renewal: if the new session is refused as well, the person is told instead of going in a circle. */
export const RENEWED_COOKIE = "masir_renewed";

export const PRODUCT = "masir" as const;

/** The product's brand art id; the unrendered template falls back to the Resana mark. */
const KNOWN: readonly string[] = PRODUCTS.map((p) => p.id);
export const BRAND_ID = (KNOWN.includes(PRODUCT) ? PRODUCT : "resana") as BrandId;
