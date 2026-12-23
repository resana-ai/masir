"use client";

import { Button } from "@resana/ui/button";
import { Input } from "@resana/ui/input";
import { NativeSelect } from "@resana/ui/select";
import { Search, X } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { useTranslations } from "next-intl";
import { useEffect, useState, useSyncExternalStore, useTransition } from "react";
import { usePathname, useRouter } from "@/i18n/navigation";
import { useDebounced } from "./action-form";

const subscribeHydration = () => () => undefined;

export interface FilterSelect {
  name: string;
  label: string;
  options: { value: string; label: string }[];
}

/**
 * Search box + selects bound to the URL (`?q=…&status=…`), so filters survive reloads, can be
 * shared as links, and the server component re-renders the list. Changing a filter returns to the first page.
 */
export function FilterBar({ search, selects = [] }: { search?: string; selects?: FilterSelect[] }) {
  const t = useTranslations("common");
  const params = useSearchParams();
  const pathname = usePathname();
  const router = useRouter();
  // These controls have no form fallback. Before hydration a selection would
  // change the field without updating the URL or the displayed results.
  const ready = useSyncExternalStore(subscribeHydration, () => true, () => false);
  const [pending, start] = useTransition();
  const [q, setQ] = useState(params.get("q") ?? "");
  const debounced = useDebounced(q, 350);

  const push = (changes: Record<string, string>) => {
    const next = new URLSearchParams(params.toString());
    for (const [key, value] of Object.entries(changes)) {
      if (value) next.set(key, value);
      else next.delete(key);
    }
    next.delete("page");
    const query = next.toString();
    start(() => router.replace(`${pathname}${query ? `?${query}` : ""}` as never, { scroll: false }));
  };

  useEffect(() => {
    if ((params.get("q") ?? "") !== debounced) push({ q: debounced });
    // only the debounced text drives this effect
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [debounced]);

  const dirty = Boolean(params.get("q") || selects.some((select) => params.get(select.name)));
  const clear = () => {
    setQ("");
    push({ q: "", ...Object.fromEntries(selects.map((select) => [select.name, ""])) });
  };

  const grid = search === undefined || selects.length > 4;
  return (
    <div role="search" aria-busy={pending} className={grid ? `mb-4 grid grid-cols-2 gap-2 sm:grid-cols-3 ${selects.length > 6 ? "lg:grid-cols-5" : "lg:grid-cols-6"}` : "mb-4 flex flex-wrap items-stretch gap-2"}>
      {search !== undefined ? (
        <div className={grid ? "relative col-span-full" : "relative min-w-56 flex-1"}>
          <Search
            aria-hidden
            className="pointer-events-none absolute start-3 top-1/2 size-4 -translate-y-1/2 text-muted"
          />
          <Input
            type="search"
            disabled={!ready}
            value={q}
            onChange={(event) => setQ(event.target.value)}
            placeholder={search}
            aria-label={search || t("search")}
            className="ps-9"
          />
        </div>
      ) : null}
      {selects.map((select) => (
        <NativeSelect
          key={select.name}
          disabled={!ready}
          aria-label={select.label}
          value={params.get(select.name) ?? ""}
          onChange={(event) => push({ [select.name]: event.target.value })}
          className={grid ? "w-full" : "min-w-36 flex-1 sm:min-w-40 sm:flex-none"}
        >
          <option value="">{select.label}</option>
          {select.options.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </NativeSelect>
      ))}
      {dirty ? (
        <Button type="button" variant="ghost" onClick={clear} disabled={!ready} className={grid ? "justify-self-start" : undefined}>
          <X aria-hidden /> {t("clearFilters")}
        </Button>
      ) : null}
    </div>
  );
}
