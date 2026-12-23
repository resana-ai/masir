"use client";

import { Plus, Search } from "lucide-react";
import { useTranslations } from "next-intl";
import { useState } from "react";
import { addLibraryItem, readLink } from "@/lib/mutations";
import type { LinkFacts } from "@/lib/types";
import { ActionForm, SubmitButton } from "./action-form";
import { AppLink } from "./app-link";
import { TextField } from "./form-field";
import { LibraryFields } from "./library-fields";

/** Adds a book or course by hand, or from what its own page says; the person sees and corrects it before saving. */
export function LibraryAdd() {
  const t = useTranslations("saved");
  const [found, setFound] = useState<LinkFacts>();
  return (
    <>
      <ActionForm action={readLink} success={t("linkRead")} onSuccess={({ data }) => setFound(data)} className="flex flex-wrap items-end gap-3 border-b border-line pb-5">
        <TextField name="url" type="url" dir="ltr" required label={t("link")} hint={t("linkHint")} placeholder="https://" maxLength={1000} className="min-w-0 flex-1 basis-72" />
        <SubmitButton variant="outline"><Search aria-hidden /> {t("linkButton")}</SubmitButton>
      </ActionForm>
      {found?.already ? (
        <p className="text-sm">
          <AppLink href={`/resources/${found.already}`} className="font-medium underline underline-offset-4">
            {t("inCatalogue")}
          </AppLink>
        </p>
      ) : null}
      <ActionForm key={found?.url} action={addLibraryItem} success={t("added")} reset onSuccess={() => setFound(undefined)} className="grid gap-4 sm:grid-cols-2">
        <LibraryFields item={found ? { title: found.title ?? "", author: found.author, format: found.format ?? "video", url: found.url } : undefined} />
        <SubmitButton className="justify-self-start sm:col-span-2"><Plus aria-hidden /> {t("addButton")}</SubmitButton>
      </ActionForm>
    </>
  );
}
