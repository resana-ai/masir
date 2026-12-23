"use client";

import { BookmarkPlus, X } from "lucide-react";
import { useTranslations } from "next-intl";
import { useSearchParams } from "next/navigation";
import { forgetSearch, keepSearch } from "@/lib/mutations";
import type { CourseSearch } from "@/lib/types";
import { ActionButton, ActionForm, SubmitButton } from "./action-form";
import { AppLink } from "./app-link";
import { TextField } from "./form-field";

/** The part of the address that is the search itself: neither the page nor the courses picked for comparing. */
export function searchOf(params: URLSearchParams): string {
  const kept = new URLSearchParams([...params].filter(([name, value]) => value && name !== "page" && name !== "pick"));
  kept.sort();
  return kept.toString();
}

/** Searches with a name: one press brings one back. */
export function SavedSearches({ searches }: { searches: CourseSearch[] }) {
  const t = useTranslations("searches");
  const now = searchOf(useSearchParams());
  const known = searches.some((one) => one.query === now);
  if (!searches.length && !now) return null;
  return (
    <div className="mb-4 grid gap-3">
      {searches.length ? (
        <ul aria-label={t("title")} className="flex flex-wrap gap-2">
          {searches.map((one) => (
            <li key={one.id} className="flex items-center rounded-full border border-line bg-surface ps-1 text-sm">
              <AppLink href={`/resources?${one.query}`} aria-current={one.query === now ? "true" : undefined} className="inline-flex min-h-9 items-center px-3 hover:underline aria-[current=true]:font-semibold">
                <bdi>{one.name}</bdi>
              </AppLink>
              <ActionButton action={forgetSearch} fields={{ search_id: one.id }} variant="ghost" size="icon" className="size-9 rounded-full" aria-label={t("forget", { name: one.name })} success={t("forgotten")}>
                <X aria-hidden />
              </ActionButton>
            </li>
          ))}
        </ul>
      ) : null}
      {now && !known ? (
        <ActionForm action={keepSearch} success={t("kept")} reset className="flex flex-wrap items-end gap-2">
          <input type="hidden" name="query" value={now} />
          <TextField name="name" label={t("name")} required maxLength={80} placeholder={t("example")} className="min-w-0 flex-1 basis-56 sm:max-w-80" />
          <SubmitButton variant="outline">
            <BookmarkPlus aria-hidden /> {t("keep")}
          </SubmitButton>
        </ActionForm>
      ) : null}
    </div>
  );
}
