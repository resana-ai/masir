/** The names of settings that are missing, local or shipped as an example; empty outside production. */
export function unfit(env: Record<string, string | undefined>): string[] {
  if (env.ENVIRONMENT !== "production") return [];
  const secret = env.SESSION_SECRET ?? "";
  const https = (url: string | undefined) => url?.startsWith("https://");
  return [
    ...(https(env.APP_URL) ? [] : ["APP_URL"]),
    // inside the cluster Core has a plain address; browsers get the public one
    ...(env.OIDC_ISSUER && https(env.OIDC_PUBLIC_ISSUER ?? env.OIDC_ISSUER) ? [] : ["OIDC_ISSUER"]),
    ...(env.API_INTERNAL_URL ? [] : ["API_INTERNAL_URL"]),
    ...(secret.length < 32 || secret.startsWith("dev-only") ? ["SESSION_SECRET"] : []),
  ];
}
