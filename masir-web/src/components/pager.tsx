import { Button } from "@resana/ui/button";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { getLocale, getTranslations } from "next-intl/server";
import { formatter } from "@/lib/format";
import { AppLink } from "./app-link";

type Params = Record<string, string | string[] | undefined>;

/** The page number of the address: 1 or more. */
export function pageOf(params: Params): number {
  const page = Number(param(params, "page"));
  return Number.isInteger(page) && page > 0 && page < 10_000 ? page : 1;
}

/** Previous and next as plain links: `?page=` is added to the current filters. */
export async function Pager({ path, params, page, pages }: { path: string; params: Params; page: number; pages: number }) {
  const t = await getTranslations("common");
  const f = formatter(await getLocale());
  if (pages < 2 && page === 1) return null;
  const to = (target: number) => {
    const query = new URLSearchParams();
    for (const [key, value] of Object.entries(params)) {
      if (key === "page" || value === undefined) continue;
      for (const v of Array.isArray(value) ? value : [value]) query.append(key, v);
    }
    if (target > 1) query.set("page", String(target));
    const text = query.toString();
    return text ? `${path}?${text}` : path;
  };
  return (
    <nav aria-label={t("pages")} className="flex items-center justify-between gap-3 py-4 text-sm">
      {page > 1 ? (
        <Button asChild variant="outline" size="sm">
          <AppLink href={to(page - 1)}>
            <ChevronRight aria-hidden className="ltr:rotate-180" />
            {t("previousPage")}
          </AppLink>
        </Button>
      ) : (
        <span className="w-24" />
      )}
      <span className="text-muted">{t("pageOf", { page: f.number(page), pages: f.number(Math.max(pages, page)) })}</span>
      {page < pages ? (
        <Button asChild variant="outline" size="sm">
          <AppLink href={to(page + 1)}>
            {t("nextPage")}
            <ChevronLeft aria-hidden className="ltr:rotate-180" />
          </AppLink>
        </Button>
      ) : (
        <span className="w-24" />
      )}
    </nav>
  );
}

/** First value of a search param. */
export function param(params: Params, key: string): string | undefined {
  const value = params[key];
  const first = Array.isArray(value) ? value[0] : value;
  return first === "" ? undefined : first;
}

/** The param when it is one of the allowed values: what somebody typed in the address never reaches the API. */
export function choice<const T extends string>(params: Params, key: string, allowed: readonly T[]): T | undefined {
  const value = param(params, key);
  return allowed.find((one) => one === value);
}
