import { type NextRequest, NextResponse } from "next/server";
import { ORG_COOKIE, REFRESH_COOKIE, RENEWED_COOKIE, SESSION_COOKIE } from "@/lib/constants";
import { env } from "@/lib/env";
import { discover, publicUrl } from "@/lib/oidc";
import { endRenewal } from "@/lib/renewal";

/** How long Core may take: a silent Core never keeps somebody signed in. */
const PATIENCE = 3_000;

export async function POST(request: NextRequest) {
  const { APP_URL, OIDC_CLIENT_ID, OIDC_CLIENT_SECRET, OIDC_ISSUER } = env();
  const refresh = request.cookies.get(REFRESH_COOKIE)?.value;
  if (refresh) await endRenewal(refresh).catch(() => undefined);
  const body = new URLSearchParams({ token: refresh ?? "", token_type_hint: "refresh_token", client_id: OIDC_CLIENT_ID });
  if (OIDC_CLIENT_SECRET) body.set("client_secret", OIDC_CLIENT_SECRET);
  const later = new Promise<undefined>((done) => setTimeout(done, PATIENCE));
  const [found] = await Promise.all([
    Promise.race([discover().catch(() => undefined), later]),
    // Core ends the 30-day renewal itself (RFC 7009): a copy of the cookie is worth nothing afterwards
    refresh &&
      fetch(`${OIDC_ISSUER}/oauth/revoke`, {
        method: "POST",
        body,
        cache: "no-store",
        signal: AbortSignal.timeout(PATIENCE),
      }).catch(() => undefined),
  ]);
  const target = found?.end_session_endpoint
    ? `${publicUrl(found.end_session_endpoint)}?post_logout_redirect_uri=${encodeURIComponent(APP_URL)}`
    : APP_URL;
  const response = NextResponse.redirect(target, { status: 303 });
  response.cookies.delete(SESSION_COOKIE);
  response.cookies.delete(ORG_COOKIE);
  // it lives on another path; left behind, it would quietly sign the person in again
  response.cookies.delete({ name: REFRESH_COOKIE, path: "/api/auth" });
  response.cookies.delete({ name: RENEWED_COOKIE, path: "/api/auth" });
  return response;
}
