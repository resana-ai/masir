"use client";

import { Button } from "@resana/ui/button";
import { Input } from "@resana/ui/input";
import { NativeSelect } from "@resana/ui/select";
import { Search, X } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { useTranslations } from "next-intl";
import { useEffect, useEffectEvent, useOptimistic, useState, useSyncExternalStore, useTransition } from "react";
import { usePathname, useRouter } from "@/i18n/navigation";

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
  const incoming = useSearchParams();
  const address = incoming.toString();
  const [chosen, chooseAddress] = useOptimistic(address);
  const params = new URLSearchParams(chosen);
  const pathname = usePathname();
  const router = useRouter();
  // These controls have no form fallback. Before hydration a selection would
  // change the field without updating the URL or the displayed results.
  const ready = useSyncExternalStore(subscribeHydration, () => true, () => false);
  const [pending, start] = useTransition();
  const [field, setField] = useState({ address, q: incoming.get("q") ?? "", typing: false, requested: null as string | null });
  // An incoming saved search or history entry replaces the draft. An answer
  // to our own navigation must leave any newer keystrokes alone.
  if (field.address !== address) {
    setField(field.requested === address
      ? { ...field, address, requested: null }
      : { address, q: incoming.get("q") ?? "", typing: false, requested: null });
  }
  const { q, typing } = field;

  const push = (changes: Record<string, string>) => {
    const next = new URLSearchParams(chosen);
    for (const [key, value] of Object.entries(changes)) {
      if (value) next.set(key, value);
      else next.delete(key);
    }
    next.delete("page");
    const query = next.toString();
    setField({ address, q: changes.q ?? q, typing: false, requested: query });
    start(() => {
      chooseAddress(query);
      return router.replace(`${pathname}${query ? `?${query}` : ""}` as never, { scroll: false });
    });
  };

  const searchNow = useEffectEvent(() => push({ q }));
  useEffect(() => {
    if (!typing) return;
    const timer = setTimeout(() => searchNow(), 350);
    return () => clearTimeout(timer);
  }, [q, typing]);

  const choose = (name: string, value: string) => {
    push(search === undefined ? { [name]: value } : { [name]: value, q });
  };

  const dirty = Boolean(params.get("q") || selects.some((select) => params.get(select.name)));
  const clear = () => {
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
            onChange={(event) => setField({ ...field, q: event.target.value, typing: true })}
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
          onChange={(event) => choose(select.name, event.target.value)}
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
