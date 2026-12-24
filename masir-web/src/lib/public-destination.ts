// Keep the public directory address in the product. Never use a shared report,
// referral token, provider query or session field as the sign-in destination.
const filters: Record<string, string> = {
  roles: "q level family page",
  resources: "q skill_id source cost length rating sort language format level access page pick ids only",
  practice: "q topic level page",
  methodology: "",
};

export function publicDestination(locale: string, path: string, query: Iterable<[string, string]>) {
  const prefix = locale === "en" ? "/en" : "";
  const section = path.split("/")[1];
  if (!section || !Object.hasOwn(filters, section) || !/^\/[a-z]+(?:\/[\w-]+)*\/?$/.test(path)) {
    return prefix + "/goals";
  }
  const allowed = new Set(filters[section]!.split(" ").filter(Boolean));
  const kept = new URLSearchParams();
  for (const [key, value] of query) {
    if (!allowed.has(key) || value.length > 256) continue;
    const next = new URLSearchParams(kept);
    next.append(key, value);
    if (next.toString().length <= 1600) kept.append(key, value);
  }
  return prefix + path + (kept.size ? "?" + kept : "");
}
