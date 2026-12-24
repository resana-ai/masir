import "server-only";
import { refresh } from "next/cache";
import { redirect } from "next/navigation";
import { getTranslations } from "next-intl/server";
import type { ActionResult } from "./action-result";
import { isProblem, problemCode } from "./api/client";
import type { ApiResult } from "./api/server";

export { flag, int, list, pathId, text } from "./form";

/**
 * Turn an API answer into an {@link ActionResult}: success refreshes the page's server data,
 * a problem keeps its localized title and per-field messages for the form.
 */
export async function settle<T>(result: ApiResult<T>, message?: string): Promise<ActionResult<T>> {
  const { data, error, response } = result;
  if (response.status === 401) redirect("/api/auth/refresh");
  if (response.ok) {
    refresh();
    return { ok: true, data, message };
  }
  const t = await getTranslations("errors");
  const problem = isProblem(error) ? error : undefined;
  const fields: Record<string, string> = {};
  const issues: unknown[] = Array.isArray(problem?.errors) ? problem.errors : [];
  for (const issue of issues) {
    if (!issue || typeof issue !== "object" || !("loc" in issue) || !Array.isArray(issue.loc)) continue;
    // ["body", "options", "max_weeks"] belongs to its last named part
    const name = issue.loc.findLast((part: unknown): part is string => typeof part === "string" && part !== "body");
    if (name) fields[name] = t("invalidField");
  }
  const code = problemCode(problem);
  const reason = (problem as { reason?: string } | undefined)?.reason;
  const known = [reason && `codes.${code}.${reason}`, code && `codes.${code}`].flatMap((key) => (key && t.has(key as never) ? [key] : []))[0];
  const title = known ? t(known as never) : undefined;
  return {
    ok: false,
    error: {
      status: response.status,
      title: title ?? (response.status === 422 ? t("invalid") : t("genericTitle")),
      detail: known || response.status === 422 ? undefined : t("genericBody"),
      code,
      fields: Object.keys(fields).length ? fields : undefined,
    },
  };
}
