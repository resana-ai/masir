"use client";

import { useTranslations } from "next-intl";
import { FORMATS } from "@/lib/options";
import type { LibraryItem } from "@/lib/types";
import { SelectField, TextField } from "./form-field";

/** What a person says about a book, course or article of their own. */
export function LibraryFields({ item }: { item?: Pick<LibraryItem, "title" | "author" | "format" | "url"> }) {
  const t = useTranslations("saved");
  const resources = useTranslations("resources");
  return (
    <>
      <TextField name="title" label={t("itemTitle")} required minLength={2} maxLength={255} defaultValue={item?.title} />
      <TextField name="author" label={t("author")} maxLength={200} defaultValue={item?.author ?? ""} />
      <SelectField
        name="format"
        label={resources("formatLabel")}
        defaultValue={item?.format ?? "book"}
        options={FORMATS.map((value) => ({ value, label: resources(`format.${value}`) }))}
      />
      <TextField name="url" label={t("address")} hint={t("addressHint")} type="url" dir="ltr" maxLength={1000} defaultValue={item?.url ?? ""} />
    </>
  );
}
